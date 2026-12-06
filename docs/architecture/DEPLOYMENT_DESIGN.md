# Deployment Design

## 1. 主要部署：本機 Windows（Option A/B 皆適用）

| 項目 | 設定 |
|---|---|
| Runtime | Python 3.12+（目前環境 3.13.17），專案內 `.venv` |
| 依賴 | `requirements.txt`（目前：python-docx、PyYAML、pytest；Phase 1 加 fastapi、uvicorn、jinja2、keyring、cryptography、feedparser） |
| 啟動 | `start.bat` → `.venv\Scripts\python -m uvicorn copilot.web.app:app --host 127.0.0.1 --port 8000` |
| 資料 | `data\copilot.db`（WAL 模式）、`private\`（真實履歷、denylist）、`backups\` |
| 秘密 | Windows Credential Manager（`keyring`）：API keys、Fernet 金鑰；`.env` 只放非秘密設定 |
| 排程 | Windows Task Scheduler，每個作業一個 task，動作為 `.venv\Scripts\python.exe -m copilot.cli <cmd>`，「不論使用者是否登入都執行」不勾選（避免儲存密碼），以使用者身分登入時執行 |
| 磁碟加密 | BitLocker（使用者確認，OPEN_ITEMS） |

不需要：WSL、Docker、Node.js、Java、Graphviz（圖由純 Python 產生；Graphviz 若存在則可選用）。

## 2. 備份與還原

- 每日 `copilot db backup` → `backups\copilot-YYYYMMDD.db`（sqlite3 online backup API，執行中也一致），保留 30 份。
- `private\` 與 `backups\` 建議同步到使用者自己的加密雲端資料夾（OneDrive Personal Vault 等）——**不是** GitHub。
- 每月還原演練：`copilot db restore backups\<file>` 到暫存路徑 → 執行 `PRAGMA integrity_check` + 計數比對（TEST_PLAN T-REL-05）。

## 3. CI（GitHub Actions，Phase 1）

```yaml
# .github/workflows/ci.yml（規劃）
on: [push, pull_request]
jobs:
  test:
    runs-on: windows-latest        # 與實際執行環境一致
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install -r requirements.txt
      - run: python -m pytest
      - run: pip install pip-audit && pip-audit -r requirements.txt
```
- CI 只跑 mock 測試，**不放任何 secrets**；不呼叫 LinkedIn / LLM。
- 私有個人 repo 的 GitHub secret scanning 不可用（研究 PARTIALLY VERIFIED），因此本機 pre-commit 掃描為 P0。

## 4. 選配：雲端（Option C，非必要）

只有在「想讓排程在電腦關機時也能跑」時才需要：
- 小型 VPS（Linux）+ systemd timer 取代 Task Scheduler；同一套 CLI。
- 資料庫仍為 SQLite（單人），或改 MongoDB Atlas（若要展示 MongoDB/Vector Search 能力）。
- 必須額外處理：主機硬化、HTTPS、OAuth redirect URI、伺服器上的秘密管理、備份加密。成本與風險見 COST_ANALYSIS。
- 不建議把真實履歷與 KB 放到雲端，除非完成上述硬化。

## 5. Logging / Monitoring

- `logs\YYYY-MM-DD.log`（JSON lines：時間、作業、結果、耗時、錯誤），保留 90 天。
- Dashboard 顯示：最近一次各排程作業結果、outbox 待處理/需對帳數、token 剩餘天數、LLM 呼叫次數與阻擋次數（來自 `llm_audit`）。
- 不使用外部監控服務（單人工具）。
