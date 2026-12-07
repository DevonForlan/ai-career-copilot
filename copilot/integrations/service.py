"""Integration status + local substitutes for Gmail / Google Calendar (O-12).

* Calendar: interview slots are stored locally and exported as .ics files the user imports by hand —
  works today with no Google authorisation and sends no invitations.
* Gmail: NOT connected. A synthetic mock inbox exercises the same classification path as pasted emails
  (tracker.classify_pasted). Real access would use the read-only scope recommended in
  docs/research/GOOGLE_GMAIL_CALENDAR_SCOPES.md and still only *propose* status changes; no send scope ever.
"""
from __future__ import annotations

import shutil
import subprocess
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from copilot import secrets, settings as S

ROOT = Path(__file__).resolve().parents[2]

MOCK_INBOX = [  # synthetic messages only — no real person or company data
    {"id": "mock-1", "from": "talent@example-db.test", "subject": "Your application for Database Reliability Engineer",
     "body": "Thank you for applying. We would like to schedule a phone screen with our recruiter next week."},
    {"id": "mock-2", "from": "noreply@example-ai.test", "subject": "Update on your application",
     "body": "Unfortunately we have decided to move forward with other candidates at this time."},
    {"id": "mock-3", "from": "hiring@example-cloud.test", "subject": "Technical interview invitation",
     "body": "We are pleased to invite you to a technical interview with the engineering team."},
]


# ---------------- calendar (.ics) ----------------

def add_entry(conn, application_id: int | None, title: str, starts_at: str, minutes: int = 60,
              location: str = "", notes: str = "") -> int:
    datetime.fromisoformat(starts_at)            # validate
    cur = conn.execute("""INSERT INTO calendar_entry(application_id, title, starts_at, minutes, location, notes)
                          VALUES (?,?,?,?,?,?)""", (application_id, title.strip(), starts_at, int(minutes), location, notes))
    return cur.lastrowid


def entries(conn, upcoming_only: bool = False) -> list[dict]:
    sql = """SELECT e.*, a.company, a.title AS app_title FROM calendar_entry e
             LEFT JOIN application a ON a.id=e.application_id"""
    if upcoming_only:
        sql += " WHERE e.starts_at >= strftime('%Y-%m-%dT%H:%M','now','localtime')"
    return [dict(r) for r in conn.execute(sql + " ORDER BY e.starts_at")]


def _ics_text(s: str) -> str:
    """RFC 5545 TEXT escaping."""
    out = (s or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return out.replace("\r\n", "\n").replace("\n", "\\n")


def ics(entry: dict) -> str:
    start = datetime.fromisoformat(entry["starts_at"])
    end = start + timedelta(minutes=int(entry["minutes"]))
    fmt = "%Y%m%dT%H%M%S"
    return "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//AI Career Copilot//local//ZH-TW", "CALSCALE:GREGORIAN",
        "BEGIN:VTIMEZONE", "TZID:Asia/Taipei", "BEGIN:STANDARD", "DTSTART:19700101T000000",
        "TZOFFSETFROM:+0800", "TZOFFSETTO:+0800", "TZNAME:CST", "END:STANDARD", "END:VTIMEZONE",
        "BEGIN:VEVENT", f"UID:{uuid.uuid5(uuid.NAMESPACE_URL, 'copilot-cal-' + str(entry['id']))}@copilot.local",
        f"DTSTAMP:{datetime.now(UTC).strftime(fmt)}Z",
        f"DTSTART;TZID=Asia/Taipei:{start.strftime(fmt)}", f"DTEND;TZID=Asia/Taipei:{end.strftime(fmt)}",
        f"SUMMARY:{_ics_text(entry['title'])}", f"LOCATION:{_ics_text(entry.get('location') or '')}",
        f"DESCRIPTION:{_ics_text(entry.get('notes') or '')}",
        "BEGIN:VALARM", "TRIGGER:-PT30M", "ACTION:DISPLAY", "DESCRIPTION:Interview in 30 minutes", "END:VALARM",
        "END:VEVENT", "END:VCALENDAR", ""])


# ---------------- status (centralised setup page) ----------------

def bitlocker_status() -> str:
    """Read-only. Shell property System.Volume.BitLockerProtection: 1=on, 2=off, 3=encrypting, others=see docs."""
    if not shutil.which("powershell"):
        return "unknown (not Windows)"
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "(New-Object -ComObject Shell.Application).NameSpace('C:').Self.ExtendedProperty('System.Volume.BitLockerProtection')"],
                             capture_output=True, text=True, timeout=15).stdout.strip()
    except Exception as e:  # noqa: BLE001
        return f"unknown ({type(e).__name__})"
    return {"1": "已啟用", "2": "未啟用", "3": "加密中", "4": "解密中", "5": "已暫停", "6": "已啟用（鎖定）"}.get(out, f"unknown ({out or 'n/a'})")


def status(conn, check_bitlocker: bool = False) -> list[dict]:
    from copilot.kb import linkedin_export as LX
    from copilot.premium import service as PR
    from copilot.providers.llm import from_settings
    from copilot.publishing import service as PS
    _, llm_label = from_settings(conn)
    pub = PS.status(conn)
    li_cfg = S.get(conn, "linkedin")
    exports = LX.find_archives(Path.home() / "Downloads") + LX.find_archives(LX.STAGE_DIR)
    imported = conn.execute("SELECT COUNT(*) FROM import_run WHERE kind='linkedin_export'").fetchone()[0]
    resumes = conn.execute("SELECT COUNT(*) FROM import_run WHERE kind='resume'").fetchone()[0]
    try:
        has_cid = bool(secrets.get("linkedin_client_id"))
    except Exception:  # noqa: BLE001
        has_cid = False
    redirect_ok = li_cfg.get("redirect_uri") == "http://127.0.0.1:8000/auth/linkedin/callback"
    ci = (ROOT / ".github" / "workflows" / "ci.yml").exists()
    rows = [
        {"name": "AI 模型", "state": "MOCK" if llm_label.startswith("mock") else "已設定", "detail": llm_label,
         "action": "設定 → AI provider（claude_cli 只送公開資料；ollama 為本機）", "who": "可選"},
        {"name": "LinkedIn 資料匯出 (O-01)", "state": "已匯入" if imported else ("已下載，待匯入" if exports else "等待本人申請/下載"),
         "detail": f"匯入 {imported} 次；找到 {len(exports)} 個匯出檔", "who": "本人（申請與身分驗證）",
         "action": "https://www.linkedin.com/mypreferences/d/download-my-data"},
        {"name": "既有履歷匯入 (O-05)", "state": "已匯入" if resumes else "未匯入", "detail": f"{resumes} 個檔案",
         "action": "知識庫 → 匯入履歷", "who": "系統"},
        {"name": "LinkedIn 發文授權 (O-07)", "state": "已連線" if pub.get("live_ready") else "未連線（使用手動/原生排程）",
         "detail": f"client id {'已設定' if has_cid else '未設定'}；redirect {'正確' if redirect_ok else '需檢查'}",
         "action": "docs/setup/LINKEDIN_DEVELOPER_APP.md", "who": "本人（Developer App、公司頁、OAuth 同意）"},
        {"name": "Premium 方案 (O-02)", "state": PR.plan(conn)["label"], "detail": "LinkedIn Premium 無 API；手動紀錄",
         "action": PR.CHECK_URL, "who": "本人確認方案"},
        {"name": "Gmail (O-12)", "state": "未連線（Mock）", "detail": "以合成信件測試分類；建議 scope gmail.metadata/readonly，永不 send",
         "action": "docs/research/GOOGLE_GMAIL_CALENDAR_SCOPES.md", "who": "本人（Google Cloud 專案 + OAuth 同意）"},
        {"name": "Google Calendar (O-12)", "state": "以 .ics 匯出替代", "detail": "不需授權、不發邀請",
         "action": "整合 → 面試行程", "who": "系統"},
        {"name": "GitHub Actions CI (O-15)", "state": "已啟用" if ci else "未啟用（token 缺 workflow scope）",
         "detail": "scripts/ci-workflow.yml", "action": "gh auth refresh -h github.com -s workflow", "who": "本人（瀏覽器核准）"},
    ]
    if check_bitlocker:
        rows.append({"name": "磁碟加密 BitLocker (O-11)", "state": bitlocker_status(), "detail": "唯讀檢查 C:，不修改設定",
                     "action": "", "who": "—"})
    return rows
