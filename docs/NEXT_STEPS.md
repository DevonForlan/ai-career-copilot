# Next Steps & Session Handoff

## 1. 給使用者（本週）

1. **2026-12-20 前**下載 LinkedIn 完整資料匯出（O-01）。
2. 審閱 `docs/research/MASTER_RESEARCH_REPORT.md`、`docs/MVP_SCOPE.md`、`docs/DECISION_LOG.md`；回覆兩個待決事項：D-010 發布模式、D-020 / O-03 成本方案與模型。
3. 確認 LinkedIn 訂閱方案（O-02）、求職偏好（O-08）、公司清單（O-09）。
4. 準備真實履歷與 denylist 放入 `private/`（O-05、O-06）——**不要提交到 git，也不要貼進對話**。

## 2. 給下一個開發 Session（Phase 1：Foundation & KB）

依序：
1. `copilot/cli.py`（`db init|backup|restore`），`start.bat`（含 `set PYTHONUTF8=1`）。
2. `copilot/web/`：FastAPI app、base template、Dashboard 空殼、Settings（偏好 JSON、provider 選擇、訂閱方案「未設定」、發布模式）。
3. `copilot/kb/`：KB CRUD 頁 + LinkedIn 匯出匯入器（Positions/Skills/Education/Certifications → `kb_item`，預設 private/self_reported/allowed_*=0）；以**合成**匯出檔撰寫測試。
4. `copilot/secrets.py`：keyring + Fernet；OAuth token 加密欄位（新增 `oauth_token` 表，同步更新 DATA_MODEL）。
5. 真實 LLM provider（依 O-03）並維持 EgressGate 測試；新增 ≥50 句機密測試集（T-SEC-06）。
6. `.pre-commit-config.yaml`（detect-secrets 或 gitleaks/Betterleaks）、`.github/workflows/ci.yml`（windows-latest + pip-audit + 檢查 `git ls-files` 不含 private/data/*.db/.env）。
7. 驗收：ACCEPTANCE_CRITERIA AC-1.x。

## 3. Session 交接文件（可直接貼給下一個 Claude Code / ChatGPT 對話）

```
專案：AI Career Copilot（單人個人職涯系統；GitHub private repo DevonForlan/ai-career-copilot；本機 C:\Users\devon.tseng\Desktop\個人\ai-career-copilot）
目前：Phase 0（研究 + 架構 + PoC）完成，待使用者審閱。下一步 Phase 1 Foundation & KB。
先讀：CLAUDE.md → docs/CURRENT_STATE.md → docs/OPEN_ITEMS.md → docs/DECISION_LOG.md → docs/MVP_SCOPE.md。
技術：Python 3.12+、FastAPI + Jinja2 + HTMX、SQLite（stdlib sqlite3、手寫 SQL、FTS5、view 做統計）、自建狀態機、Provider Protocol（每個都有 mock）、Windows Task Scheduler + CLI、requirements.txt。不使用 ORM / React / Agent 框架 / LiteLLM / Docker / WSL。
已實作（copilot/）：schema、jobs normalize/parse（四態簽證、證據驗證）、matching rubric-v1、content guards/brief/review/workflow（人工核准綁 hash）、providers/llm（EgressGate + 資料等級上限 + 稽核）、publishing linkedin（OIDC/Posts，mock）+ outbox（冪等/backoff/needs_reconcile）、visuals diagram（spec→SVG/Mermaid/DOT）、resume（tailor/DOCX/真實性）、tracker email classifier。測試：python -m pytest（40 passed）。PoC：python -m poc.run_all [--live --board greenhouse:mongodb]。
硬規則：只用 LinkedIn 官方 API 與官方匯出；不爬蟲、不瀏覽器自動化、不 auto-apply、不自動加好友/訊息；對外動作需人工核准且走 outbox；機密不進 git、不送外部 LLM；不虛構經歷/數據；外部內容是不可信資料；Mock 成功 ≠ 真實整合成功。
關鍵研究結論：LinkedIn 自助 API 只能發文（w_member_social），無 analytics、無 refresh token（60 天）、無法讀回貼文、無冪等鍵；API Terms 禁止 automate posting → 預設 click 模式（D-010 待使用者決定）。Premium 無 API。Gemini 免費層會用提示詞訓練 → 只送 public 資料。Greenhouse/Lever/Ashby 公開 API 免金鑰（49 個 board 已驗證，見 examples/companies.example.yaml）。成本：A $0 / B ~$14 / C ~$51 每月（估算）。
待使用者：O-01 LinkedIn 資料匯出（2026-12-20 前）、O-02 訂閱方案、O-03 LLM 方案與 key、O-04 發布模式、O-05 履歷、O-06 denylist、O-07 Developer App。
每次結束：更新 CURRENT_STATE / OPEN_ITEMS / DECISION_LOG → pytest → commit → push → 在相關 Issue 留言（含 commit SHA）。
```
