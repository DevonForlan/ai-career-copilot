"""Phase 1 platform: migrations, backup/restore, settings, secrets, LinkedIn export import, CLI, commit gate."""
import io
import json
import sqlite3
import zipfile

import pytest

from copilot import db, secrets, settings
from copilot.kb import linkedin_export as LX
from copilot.kb import store


def test_migrations_idempotent_and_recorded(tmp_path):
    p = tmp_path / "a.db"
    c = db.connect(p)
    names = [r[0] for r in c.execute("SELECT name FROM schema_migrations ORDER BY name")]
    assert names == ["001_base.sql", "002_phase1.sql", "003_phase6.sql", "004_job_indexes.sql", "005_kb_merge.sql"]
    assert db.migrate(c) == []                       # second run applies nothing
    cols = {r[1] for r in c.execute("PRAGMA table_info(kb_item)")}
    assert "external_key" in cols
    c.close()


def test_split_handles_semicolons_in_comments_and_strings():
    stmts = db._split("-- it's; tricky\nCREATE TABLE t(x TEXT DEFAULT 'a;b');\n-- only comment;\nINSERT INTO t VALUES ('c;d');")
    assert len(stmts) == 2 and stmts[0].lstrip().startswith(("-- it's", "CREATE"))


def test_backup_restore_roundtrip(tmp_path):
    c = db.connect(tmp_path / "live.db")
    store.save_item(c, kind="note", title="keep me")
    b = db.backup(c, tmp_path / "backups" / "copilot-1.db")
    rep = db.restore(b, tmp_path / "restored.db")
    assert rep["integrity"] == "ok" and rep["counts"]["kb_item"] == 1
    r = sqlite3.connect(tmp_path / "restored.db").execute("SELECT title FROM kb_item").fetchone()
    assert r[0] == "keep me"


def test_prune_backups(tmp_path):
    for i in range(5):
        (tmp_path / f"copilot-{i}.db").write_bytes(b"x")
    removed = db.prune_backups(tmp_path, keep=2)
    assert len(removed) == 3 and len(list(tmp_path.glob("copilot-*.db"))) == 2


def test_settings_defaults_merge_and_update(conn):
    p = settings.get(conn, "preferences")
    assert p["_confirmed"] is False and "Taiwan" in p["target_countries"]
    settings.update(conn, "preferences", strict_location=False, _confirmed=True)
    p2 = settings.get(conn, "preferences")
    assert p2["strict_location"] is False and p2["_confirmed"] is True and p2["target_titles"]   # defaults kept


def test_denylist_roundtrip(private_dir):
    settings.save_denylist(["ACME-CUSTOMER", " ", "proj-falcon"])
    assert settings.load_denylist() == ["ACME-CUSTOMER", "proj-falcon"]
    assert (private_dir / "denylist.txt").exists()


def test_secrets_never_expose_values(conn):
    assert secrets.status()["anthropic_api_key"] is False
    secrets.set("anthropic_api_key", "sk-ant-test-1234567890")
    assert secrets.status()["anthropic_api_key"] is True
    assert "1234567890" not in secrets.masked("anthropic_api_key")
    with pytest.raises(ValueError):
        secrets.set("anthropic_api_key", "")


def test_oauth_token_encrypted_at_rest(conn):
    secrets.save_token(conn, "linkedin", {"access_token": "AQV-secret-token", "scope": "w_member_social"},
                       "urn:li:person:abc", "2027-02-01T00:00:00Z")
    raw = conn.execute("SELECT ciphertext FROM oauth_token").fetchone()[0]
    assert b"AQV-secret-token" not in raw
    assert secrets.load_token(conn, "linkedin")["access_token"] == "AQV-secret-token"
    assert secrets.token_info(conn, "linkedin")["subject"] == "urn:li:person:abc"


def test_secret_store_unavailable_has_no_plaintext_fallback(conn):
    class Broken:
        def get_password(self, *a): raise secrets.SecretStoreUnavailable("none")
    secrets.use_backend(Broken())
    with pytest.raises(secrets.SecretStoreUnavailable):
        secrets.get("anthropic_api_key")
    assert secrets.status() == {k: False for k in secrets.KNOWN}


# ---------------- LinkedIn export (synthetic archive; real schema names) ----------------

def synthetic_export(path, connections=True):
    files = {
        "Profile.csv": "First Name,Last Name,Maiden Name,Address,Birth Date,Headline,Summary,Industry,Zip Code,Geo Location,Twitter Handles,Websites,Instant Messengers\n"
                       "Alex,Example,,1 Fake St,Jan 1 1990,Database Engineer,Runs MongoDB clusters.,Software,100,Taipei City,,,\n",
        "Positions.csv": "Company Name,Title,Description,Location,Started On,Finished On\n"
                         'Example Corp,Senior DBA,"• Migrated 40 replica sets to MongoDB 7.0 with zero downtime\n• Built Python tooling for backup verification",Taipei,Mar 2021,\n'
                         "Old Co,Engineer,,Taipei,Jan 2018,Feb 2021\n",
        "Education.csv": "School Name,Start Date,End Date,Notes,Degree Name,Activities\nExample University,2010,2014,,BSc Computer Science,\n",
        "Skills.csv": "Name\nMongoDB\nPython\nUnderwater Basket Weaving\n",
        "Certifications.csv": "Name,Url,Authority,Started On,Finished On,License Number\nMongoDB Associate DBA,,MongoDB,Nov 2026,,\n",
        "Languages.csv": "Name,Proficiency\nEnglish,Professional working proficiency\n",
        "Email Addresses.csv": "Email Address,Confirmed,Primary,Updated On\nalex@example.com,Yes,Yes,\n",
        "Shares.csv": "Date,ShareLink,ShareCommentary,SharedUrl,MediaUrl,Visibility\n2026-01-02,https://linkedin.example/post/1,"
                      '"A long enough public post about MongoDB change streams and resume tokens, written by me.",,,MEMBER_NETWORK\n',
    }
    if connections:
        files["Connections.csv"] = ('Notes:\n"When exporting your connection data, you may notice that some of the email addresses are missing."\n\n'
                                    "First Name,Last Name,URL,Email Address,Company,Position,Connected On\n"
                                    "Pat,Person,https://x,,Acme,Engineer,01 Jan 2026\nSam,Sample,https://y,,,,02 Jan 2026\n")
    with zipfile.ZipFile(path, "w") as z:
        for n, t in files.items():
            z.writestr(n, t)
    return path


def test_import_linkedin_export(conn, tmp_path, private_dir):
    zp = synthetic_export(tmp_path / "Complete_LinkedInDataExport_12-07-2026.zip")
    staged = LX.stage_archive(zp)
    assert staged.parent == private_dir / "linkedin_export"
    rep = LX.import_archive(conn, staged)
    kinds = store.counts(conn)
    assert kinds["experience"] == 2 and kinds["achievement"] == 2 and kinds["education"] == 1
    assert kinds["certification"] == 1 and kinds["language"] == 1 and kinds["writing_sample"] == 1
    # sensitive profile fields and third-party/contact data are never imported
    dump = json.dumps([dict(r) for r in conn.execute("SELECT title, body FROM kb_item")])
    assert "Fake St" not in dump and "1990" not in dump and "alex@example.com" not in dump and "Pat" not in dump
    assert any("Birth Date" in w for w in rep.warnings)
    assert rep.connections_schema["rows"] == 2 and rep.connections_schema["company_filled"] == 1
    assert rep.connections_schema["email_filled"] == 0
    assert "NOT imported" in rep.files["connections"]["action"]
    assert "NOT imported" in rep.files["email addresses"]["action"]
    # defaults are conservative: private, self_reported, not resume-allowed
    row = conn.execute("SELECT * FROM kb_item WHERE kind='experience' LIMIT 1").fetchone()
    assert row["confidentiality"] == "private" and row["allowed_for_resume"] == 0 and row["verification"] == "self_reported"
    skills = {s["skill"]: s for s in store.list_skills(conn)}
    assert "mongodb" in {k.lower() for k in skills} and all(s["verification"] == "unverified" for s in skills.values())


def test_import_is_idempotent(conn, tmp_path, private_dir):
    zp = synthetic_export(tmp_path / "Basic_LinkedInDataExport_x.zip", connections=False)
    LX.import_archive(conn, zp)
    n = conn.execute("SELECT COUNT(*) FROM kb_item").fetchone()[0]
    rep2 = LX.import_archive(conn, zp)
    assert conn.execute("SELECT COUNT(*) FROM kb_item").fetchone()[0] == n
    assert rep2.created == 0 and rep2.updated > 0
    assert conn.execute("SELECT COUNT(*) FROM import_run").fetchone()[0] == 2


def test_find_archives(tmp_path):
    synthetic_export(tmp_path / "Complete_LinkedInDataExport_1.zip")
    (tmp_path / "other.zip").write_bytes(b"x")
    assert [p.name for p in LX.find_archives(tmp_path)] == ["Complete_LinkedInDataExport_1.zip"]


def test_user_edits_survive_reimport_flags(conn, tmp_path, private_dir):
    zp = synthetic_export(tmp_path / "Complete_LinkedInDataExport_2.zip", connections=False)
    LX.import_archive(conn, zp)
    exp = store.list_items(conn, kind="experience")[0]
    store.save_item(conn, item_id=exp["id"], kind="experience", title=exp["title"], body=exp["body"],
                    verification="verified", allowed_for_resume=True)
    LX.import_archive(conn, zp)
    again = store.get_item(conn, exp["id"])
    assert again["verification"] == "verified" and again["allowed_for_resume"] == 1


# ---------------- CLI + commit gate ----------------

def test_cli_db_init_and_backup(tmp_path, capsys):
    from copilot import cli
    dbp = tmp_path / "x" / "copilot.db"
    assert cli.main(["--db", str(dbp), "db", "init"]) == 0
    assert cli.main(["--db", str(dbp), "db", "backup"]) == 0
    assert list((dbp.parent / "backups").glob("copilot-*.db"))
    assert cli.main(["--db", str(dbp), "auth", "check"]) == 0
    assert "secret store" in capsys.readouterr().out


def test_commit_gate_patterns():
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location("cc", pathlib.Path(__file__).parents[1] / "scripts" / "check_commit.py")
    cc = importlib.util.module_from_spec(spec); spec.loader.exec_module(cc)
    for bad in ("private/denylist.txt", "data/copilot.db", "x/Complete_LinkedInDataExport_1.zip", ".env", "output/resumes/a.docx"):
        assert cc.FORBIDDEN_PATH.search(bad), bad
    for ok in ("copilot/db.py", "tests/fixtures/synthetic_profile.json", ".env.example"):
        assert not cc.FORBIDDEN_PATH.search(ok), ok
    assert any(rx.search("key=sk-ant-" + "a" * 30) for _, rx in cc.SECRET)
