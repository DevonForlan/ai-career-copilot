"""Local Chinese/English de-duplication of KB records (rules + a local multilingual embedding model).

Everything runs on this machine: record text is never sent anywhere. The embedding model
(sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2, Apache-2.0, ONNX via fastembed) is downloaded once
into data/cache/models; if it is unavailable, rules alone are used and every pair goes to the review queue.

Merges are reversible (kb_item.merged_into + kb_merge audit row); nothing is deleted and verification is never
changed — a merge is NOT a confirmation of the content. Only high-confidence pairs are auto-applied
(decided_by='system'); everything else waits as 'suggested' for a human.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
KINDS = ("experience", "project", "education", "achievement", "note")
HIGH, LOW = 0.86, 0.70


class Embedder:
    def __init__(self, cache_dir: Path):
        self.model = None
        try:
            from fastembed import TextEmbedding
            self.model = TextEmbedding(MODEL, cache_dir=str(cache_dir))
        except Exception:  # noqa: BLE001
            self.model = None

    @property
    def name(self) -> str:
        return f"embedding:{MODEL.split('/')[-1]}" if self.model else "rules-only"

    def vectors(self, texts: list[str]):
        if not self.model or not texts:
            return None
        import numpy as np
        v = np.array(list(self.model.embed(texts)))
        return v / np.linalg.norm(v, axis=1, keepdims=True)


def _text(item: dict) -> str:
    b = item["body"] if isinstance(item["body"], dict) else json.loads(item["body"] or "{}")
    parts = [item["title"], b.get("title", ""), b.get("company", ""), b.get("school", ""), b.get("text", "")]
    parts += b.get("bullets", [])[:3] if isinstance(b.get("bullets"), list) else []
    return " ".join(p for p in parts if p)[:600]


def _latin(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z0-9+#.\-]{1,}", s.lower()) if len(w) > 2}


def _numbers(s: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?%?", s))


def _dates(item: dict) -> tuple[str, str]:
    b = json.loads(item["body"] or "{}")
    return (b.get("start") or "", b.get("end") or "")


def _is_cjk(s: str) -> bool:
    return len(re.findall(r"[一-鿿]", s)) > len(s) * 0.15


def candidates(conn, embedder: Embedder | None = None) -> list[dict]:
    rows = [dict(r) for r in conn.execute(
        f"SELECT * FROM kb_item WHERE merged_into IS NULL AND kind IN ({','.join('?' * len(KINDS))})", KINDS)]
    decided = {(r["kept_id"], r["merged_id"]) for r in conn.execute("SELECT kept_id, merged_id FROM kb_merge")}
    out = []
    for kind in KINDS:
        items = [r for r in rows if r["kind"] == kind]
        if len(items) < 2:
            continue
        texts = [_text(r) for r in items]
        vec = embedder.vectors(texts) if embedder else None
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                ta, tb = texts[i], texts[j]
                reasons, score = [], 0.0
                cos = float(vec[i] @ vec[j]) if vec is not None else None
                la, lb = _latin(ta), _latin(tb)
                jac = len(la & lb) / len(la | lb) if la | lb else 0.0
                da, db_ = _dates(a), _dates(b)
                same_dates = bool(da[0]) and da == db_
                na, nb = _numbers(ta) - {da[0], da[1]}, _numbers(tb) - {db_[0], db_[1]}
                num_conflict = bool(na and nb and not (na & nb))
                if cos is not None:
                    score = cos
                    reasons.append(f"multilingual similarity {cos:.2f}")
                else:
                    score = jac
                    reasons.append(f"shared English/technical terms {jac:.2f} (rules only)")
                if kind in ("experience", "education", "project"):
                    if same_dates:
                        score = min(1.0, score + 0.15)
                        reasons.append(f"identical dates {da[0]}–{da[1] or 'present'}")
                    elif da[0] and db_[0] and da[0] != db_[0]:
                        score -= 0.25
                        reasons.append("different start dates")
                if kind == "achievement" and a["parent_id"] and b["parent_id"] and a["parent_id"] != b["parent_id"]:
                    pa, pb = (conn.execute("SELECT merged_into FROM kb_item WHERE id=?", (x,)).fetchone()[0] for x in (a["parent_id"], b["parent_id"]))
                    if not ({a["parent_id"], pa} & {b["parent_id"], pb}):
                        reasons.append("under different (unmerged) jobs")
                        score -= 0.05
                if num_conflict:
                    score -= 0.15
                    reasons.append(f"different numbers {sorted(na)[:3]} vs {sorted(nb)[:3]}")
                if _is_cjk(ta) != _is_cjk(tb):
                    reasons.append("cross-language pair (EN/ZH)")
                if score < LOW:
                    continue
                # keep the English record (the Master Resume is English-first); otherwise the richer one
                keep, drop = (a, b)
                if _is_cjk(ta) and not _is_cjk(tb) or (_is_cjk(ta) == _is_cjk(tb) and len(tb) > len(ta)):
                    keep, drop = b, a
                if (keep["id"], drop["id"]) in decided or (drop["id"], keep["id"]) in decided:
                    continue
                conf = "high" if score >= HIGH and not num_conflict and (kind != "experience" or same_dates) else "low"
                out.append({"kept_id": keep["id"], "merged_id": drop["id"], "kind": kind, "score": round(score, 3),
                            "confidence": conf, "reasons": reasons})
    # one record is merged at most once: keep the strongest suggestion per merged_id
    best = {}
    for c in sorted(out, key=lambda c: -c["score"]):
        if c["merged_id"] not in best and c["kept_id"] not in best:
            best[c["merged_id"]] = c
    return list(best.values())


def run(conn, cache_dir: Path, auto_apply: bool = True) -> dict:
    emb = Embedder(cache_dir)
    cands = candidates(conn, emb)
    applied = suggested = 0
    for c in cands:
        status = "applied" if (auto_apply and c["confidence"] == "high" and emb.model) else "suggested"
        conn.execute("""INSERT OR IGNORE INTO kb_merge(kept_id, merged_id, kind, score, confidence, method, reasons, status,
                        decided_by, decided_at) VALUES (?,?,?,?,?,?,?,?,?, CASE WHEN ?='applied' THEN strftime('%Y-%m-%dT%H:%M:%SZ','now') END)""",
                     (c["kept_id"], c["merged_id"], c["kind"], c["score"], c["confidence"], f"rules+{emb.name}",
                      json.dumps(c["reasons"], ensure_ascii=False), status, "system" if status == "applied" else None, status))
        if status == "applied":
            conn.execute("UPDATE kb_item SET merged_into=? WHERE id=? AND merged_into IS NULL", (c["kept_id"], c["merged_id"]))
            applied += 1
        else:
            suggested += 1
    conn.commit()
    return {"method": emb.name, "pairs": len(cands), "auto_applied_high_confidence": applied, "to_review": suggested}


def decide(conn, merge_id: int, action: str) -> None:
    """Human decision on a merge: apply | reject | undo. Never touches verification or content."""
    m = conn.execute("SELECT * FROM kb_merge WHERE id=?", (merge_id,)).fetchone()
    if not m:
        raise ValueError("unknown merge")
    if action == "apply":
        conn.execute("UPDATE kb_item SET merged_into=? WHERE id=?", (m["kept_id"], m["merged_id"]))
        status = "applied"
    elif action in ("undo", "reject"):
        conn.execute("UPDATE kb_item SET merged_into=NULL WHERE id=? AND merged_into=?", (m["merged_id"], m["kept_id"]))
        status = "undone" if action == "undo" else "rejected"
    else:
        raise ValueError(action)
    conn.execute("UPDATE kb_merge SET status=?, decided_by='human', decided_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE id=?",
                 (status, merge_id))
    conn.commit()


def queue(conn, status: str | None = None) -> list[dict]:
    sql = """SELECT m.*, k.title AS kept_title, d.title AS merged_title FROM kb_merge m
             JOIN kb_item k ON k.id=m.kept_id JOIN kb_item d ON d.id=m.merged_id"""
    args = []
    if status:
        sql += " WHERE m.status=?"; args.append(status)
    sql += " ORDER BY m.status='suggested' DESC, m.score DESC"
    return [dict(r, reasons=json.loads(r["reasons"])) for r in conn.execute(sql, args)]
