"""Command line for scheduled/maintenance tasks.  Usage: python -m copilot.cli <command> [...]

  db init | db backup | db restore <file>
  jobs import-watchlist [path] [--all] | jobs fetch | jobs score
  kb import-linkedin [--path ZIP | --scan-downloads]
  publish reminders          list approved posts not yet published (no posting happens here)
  auth check                 secret store + LinkedIn token status (no secret values printed)
  serve [--port 8000]        run the dashboard on 127.0.0.1
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from copilot import db, secrets


def _conn(args):
    return db.connect(args.db)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="copilot")
    ap.add_argument("--db", default=str(db.DEFAULT_DB))
    sub = ap.add_subparsers(dest="group", required=True)

    g = sub.add_parser("db"); g.add_argument("action", choices=["init", "backup", "restore"]); g.add_argument("file", nargs="?")
    g = sub.add_parser("jobs"); g.add_argument("action", choices=["import-watchlist", "fetch", "score"])
    g.add_argument("path", nargs="?", default=str(db.ROOT / "examples" / "companies.example.yaml")); g.add_argument("--all", action="store_true")
    g = sub.add_parser("kb"); g.add_argument("action", choices=["import-linkedin", "import-resumes", "denylist-candidates"])
    g.add_argument("--path"); g.add_argument("--scan-downloads", action="store_true")
    g.add_argument("--dir", action="append", default=[], help="folder to read (resumes) or whose sub-folder NAMES become denylist candidates")
    g = sub.add_parser("publish"); g.add_argument("action", choices=["reminders"])
    g = sub.add_parser("auth"); g.add_argument("action", choices=["check"])
    g = sub.add_parser("serve"); g.add_argument("--port", type=int, default=8000)
    a = ap.parse_args(argv)

    if a.group == "serve":
        import uvicorn
        from copilot.web.app import create_app
        uvicorn.run(create_app(a.db), host="127.0.0.1", port=a.port)   # never 0.0.0.0
        return 0

    if a.group == "db":
        if a.action == "init":
            c = _conn(a); print("migrations:", [r[0] for r in c.execute("SELECT name FROM schema_migrations")]); return 0
        if a.action == "backup":
            c = _conn(a)
            folder = Path(a.db).parent / "backups"
            dest = db.backup(c, folder / f"copilot-{datetime.now():%Y%m%d-%H%M%S}.db")
            removed = db.prune_backups(folder)
            print(f"backup: {dest} (pruned {len(removed)})"); return 0
        if a.action == "restore":
            if not a.file:
                print("usage: db restore <backup-file>"); return 2
            cur = Path(a.db)
            if cur.exists():   # keep the current DB so a restore can be undone
                safety = cur.with_name(f"pre-restore-{datetime.now():%Y%m%d-%H%M%S}.db")
                db.backup(db.connect(cur, migrate_db=False), safety)
                print(f"current DB saved to {safety}")
            print(json.dumps(db.restore(a.file, cur), indent=2)); return 0

    if a.group == "jobs":
        from copilot.jobs import service as JS
        c = _conn(a)
        if a.action == "import-watchlist":
            print("companies imported:", JS.import_watchlist(c, Path(a.path), only_verified=not a.all)); return 0
        if a.action == "fetch":
            bad = 0
            for r in JS.fetch_all(c):
                print(f"{r.company:30} {r.status:8} fetched={r.fetched} new={r.new} closed={r.closed}")
                bad += r.status != "ok"
            print("scored:", JS.parse_and_score(c)); return 1 if bad and bad == len(JS.companies(c, "target")) else 0
        if a.action == "score":
            print("scored:", JS.parse_and_score(c)); return 0

    if a.group == "kb" and a.action == "denylist-candidates":
        from copilot.kb import denylist_candidates as DC
        terms = DC.gather([Path(d) for d in a.dir])
        print(f"found {len(terms)} candidate terms, {DC.add_candidates(terms)} new; review them in Settings (pending until accepted)")
        return 0

    if a.group == "kb" and a.action == "import-resumes":
        from copilot.kb import resume_import as RI
        c = _conn(a)
        files = [f for d in a.dir for f in RI.find_resumes(Path(d))] + ([Path(a.path)] if a.path else [])
        if not files:
            print("no .docx/.pdf/.txt/.md resumes found; give --dir <folder> or --path <file>"); return 1
        for f in files:
            rep = RI.import_resume(c, RI.stage(f))
            secs = ", ".join(f"{k}:{v['entries'] or v['lines']}" for k, v in rep.sections.items() if k != "_preamble")
            print(f"  {f.name}: created={rep.created} duplicates={rep.duplicates} confidential={rep.confidential} "
                  f"skills+={len(rep.skills_suggested)} [{secs}] {' '.join(rep.warnings)}")
        print("All records are 'unverified' + private: review them in Knowledge base before use.")
        return 0

    if a.group == "kb":
        from copilot.kb import linkedin_export as LX
        c = _conn(a)
        if a.path:
            path = Path(a.path)
        elif a.scan_downloads:
            found = LX.find_archives(Path.home() / "Downloads")
            if not found:
                print("No LinkedIn export zip in Downloads yet. Request it at "
                      "https://www.linkedin.com/mypreferences/d/download-my-data"); return 1
            path = found[0]
        else:
            print("give --path or --scan-downloads"); return 2
        rep = LX.import_archive(c, LX.stage_archive(path))
        print(json.dumps({k: v for k, v in rep.to_dict().items() if k != "files"}, indent=2, ensure_ascii=False))
        for f, info in rep.files.items():
            print(f"  {f:35} rows={info['rows']:<5} {info['action']}")
        return 0

    if a.group == "publish":
        c = _conn(a)
        rows = c.execute("SELECT id, topic, approved_at FROM post WHERE state IN ('approved','scheduled') ORDER BY approved_at").fetchall()
        for r in rows:
            print(f"post #{r['id']} approved {r['approved_at']}: {r['topic']}  -> open http://127.0.0.1:8000/content/{r['id']}")
        if not rows:
            print("no approved posts waiting")
        return 0

    if a.group == "auth":
        c = _conn(a)
        try:
            print("secret store:", json.dumps(secrets.status()))
        except secrets.SecretStoreUnavailable as e:
            print("secret store unavailable:", e)
        print("linkedin token:", json.dumps(secrets.token_info(c, "linkedin")))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
