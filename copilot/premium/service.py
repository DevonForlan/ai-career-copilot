"""LinkedIn Premium: plan capability matrix, manual InMail ledger and hand-copied insights (O-02).

Premium has NO API. Nothing here talks to LinkedIn: the user records what they see on LinkedIn by hand.
The plan stays "unset"/"unknown" until the user confirms it on LinkedIn's own subscription page.
Facts and sources: docs/research/LINKEDIN_PREMIUM_AND_SETUP.md (credits may change — re-check yearly).
"""
from __future__ import annotations

from datetime import date

from copilot import settings as S

CHECK_URL = "https://www.linkedin.com/mypreferences/d/premium-manage-account"   # official page; the user checks their own plan

# inmail_monthly / inmail_max: per LinkedIn Help (2026-12-07, research doc). Unused credits roll over up to the max;
# a reply/accept/decline within 90 days credits the InMail back; cancelling drops the balance to 0.
PLANS = {
    "unset": {"label": "未確認", "inmail_monthly": None, "features": []},
    "free": {"label": "免費帳號", "inmail_monthly": 0, "features": ["基本求職", "Easy Apply（本系統不自動使用）"]},
    "premium_career": {"label": "Premium Career", "inmail_monthly": 5, "inmail_max": 15,
                       "features": ["InMail", "Who viewed your profile（365 天）", "Applicant insights / Top Applicant 職缺",
                                    "AI 履歷 / 求職信建議（LinkedIn 站內）", "LinkedIn Learning"]},
    "premium_business": {"label": "Premium Business", "inmail_monthly": 15, "inmail_max": 45,
                         "features": ["InMail", "Who viewed your profile", "Company insights", "Unlimited people browsing",
                                      "LinkedIn Learning"]},
    "premium_all_in_one": {"label": "Premium All-in-One", "inmail_monthly": 30, "inmail_max": 90,
                           "features": ["InMail", "Career + Business features", "LinkedIn Learning"]},
    "sales_navigator_core": {"label": "Sales Navigator Core", "inmail_monthly": 50, "inmail_max": 150,
                             "features": ["InMail", "Advanced lead search", "Lead lists"]},
    "recruiter_lite": {"label": "Recruiter Lite", "inmail_monthly": 30, "inmail_max": 120,
                       "features": ["InMail", "Recruiter search", "Project pipeline"]},
}
API_NOTE = "LinkedIn Premium 不提供任何 API；本系統只做手動紀錄，不會讀取或操作 LinkedIn。"


def plan(conn) -> dict:
    key = S.get(conn, "linkedin").get("plan", "unset")
    info = PLANS.get(key, PLANS["unset"])
    return {"key": key, **info}


def balance(conn) -> int:
    return conn.execute("SELECT COALESCE(SUM(delta),0) FROM inmail_ledger").fetchone()[0]


def ledger(conn, limit: int = 100) -> list[dict]:
    return [dict(r) for r in conn.execute(
        """SELECT l.*, a.company, a.title FROM inmail_ledger l LEFT JOIN application a ON a.id=l.application_id
           ORDER BY l.occurred_on DESC, l.id DESC LIMIT ?""", (limit,))]


SIGN = {"grant": 1, "refund": 1, "used": -1, "expired": -1, "adjust": 1}


def record(conn, kind: str, amount: int, occurred_on: str | None = None, note: str = "",
           application_id: int | None = None) -> int:
    if kind not in SIGN:
        raise ValueError(f"unknown kind {kind}")
    if kind != "adjust" and amount < 0:
        raise ValueError("amount must be positive; the kind sets the sign")
    delta = SIGN[kind] * amount
    if kind == "used" and balance(conn) + delta < 0:
        raise ValueError("InMail balance would go negative — record the monthly grant first")
    cur = conn.execute("INSERT INTO inmail_ledger(occurred_on, kind, delta, note, application_id) VALUES (?,?,?,?,?)",
                       (occurred_on or date.today().isoformat(), kind, delta, note.strip() or None, application_id))
    return cur.lastrowid


def grant_this_month(conn) -> int | None:
    """Add this month's plan credits once (idempotent per month). Returns rows added or None if plan unknown."""
    p = plan(conn)
    if not p["inmail_monthly"]:
        return None
    month = date.today().strftime("%Y-%m")
    if conn.execute("SELECT 1 FROM inmail_ledger WHERE kind='grant' AND substr(occurred_on,1,7)=? AND note LIKE 'monthly grant%'",
                    (month,)).fetchone():
        return 0
    room = max(0, (p.get("inmail_max") or 10**6) - balance(conn))      # credits roll over only up to the plan maximum
    amount = min(p["inmail_monthly"], room)
    if amount:
        record(conn, "grant", amount, note=f"monthly grant ({p['label']}; verify on LinkedIn)")
    return 1


def insights(conn, limit: int = 50) -> list[dict]:
    return [dict(r) for r in conn.execute(
        """SELECT i.*, j.title AS job_title, j.company FROM premium_insight i LEFT JOIN job j ON j.id=i.job_id
           ORDER BY i.captured_on DESC, i.id DESC LIMIT ?""", (limit,))]


def add_insight(conn, kind: str, subject: str, note: str, job_id: int | None = None, captured_on: str | None = None) -> int:
    cur = conn.execute("INSERT INTO premium_insight(captured_on, kind, subject, note, job_id) VALUES (?,?,?,?,?)",
                       (captured_on or date.today().isoformat(), kind, subject.strip(), note.strip(), job_id))
    return cur.lastrowid
