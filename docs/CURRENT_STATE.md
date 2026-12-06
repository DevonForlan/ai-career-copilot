# Current State

> 最後更新：2026-12-06｜階段：**Phase 0 完成（待使用者審閱）**｜追蹤：GitHub Issue #1

## 一句話

研究、架構、MVP 與路線圖已完成；核心邏輯（職缺解析/匹配、內容 brief/查核、核准狀態機、LinkedIn outbox、技術圖、履歷、Email 分類、egress gate）已有可執行 PoC 與 40 個通過的測試；**尚無 UI、尚未呼叫任何真實 LinkedIn / LLM / Gmail API**。

## 完成度

| 項目 | 狀態 | 說明 |
|---|---|---|
| Phase -1 初始化 | ✅ 完成 | 本機目錄、private repo、Issue #1、首次 push |
| 研究文件（19 份） | ✅ 完成 | `docs/research/`；部分價格/條款標為 UNVERIFIED，需人工以瀏覽器確認 |
| 架構文件（8 份） | ✅ 完成 | `docs/architecture/` |
| 產品文件（10 份） | ✅ 完成 | `docs/` |
| PoC 程式碼 | ◐ 部分 | 見下表；UI、CLI、真實 provider 未做 |
| 真實 API 整合 | ◐ 僅公開職缺 API | LinkedIn/LLM/Gmail 為 Mock |

## PoC 狀態

| 元件 | 檔案 | 測試 | 真實/Mock |
|---|---|---|---|
| SQLite schema + views | `copilot/schema.sql`, `copilot/db.py` | ✅ | — |
| 職缺標準化/去重/upsert | `copilot/jobs/normalize.py` | ✅ + 真實樣本合約測試 | 真實 API（live）+ fixture |
| JD 解析 + 四態簽證 | `copilot/jobs/parse.py` | ✅ | 真實樣本 + 合成 |
| 匹配 rubric-v1 | `copilot/matching/engine.py` | ✅ | 真實 + 合成 |
| 機密/原創性 guards | `copilot/content/guards.py` | ✅ | — |
| Research brief + review | `copilot/content/brief.py` | ✅ | Mock LLM |
| Post 狀態機 | `copilot/content/workflow.py` | ✅ | — |
| LLM provider + EgressGate | `copilot/providers/llm.py` | ✅ | Mock；Anthropic adapter 未真實呼叫 |
| LinkedIn OIDC/Posts | `copilot/publishing/linkedin.py` | ✅ | **Mock** |
| Outbox | `copilot/publishing/outbox.py` | ✅ | Mock |
| 技術圖 | `copilot/visuals/diagram.py` | ✅ | — |
| 履歷 tailor/DOCX | `copilot/resume/render.py` | ✅ | 合成 |
| Email 分類 | `copilot/tracker/email_classifier.py` | ✅ | 合成 |
| 端到端 runner | `poc/run_all.py` | 手動執行成功 | Mock + `--live` 真實職缺 |

## 最新測試結果（2026-12-06）

- `python -m pytest` → **40 passed**
- `python -m poc.run_all` → 全部 PoC 成功，輸出於 `examples/poc_output/`
- `python -m poc.run_all --live --board greenhouse:mongodb --board greenhouse:elastic --board ashby:redis --board lever:spotify` → 4/4 HTTP 200，共 936 筆職缺標準化並評分（以合成 persona）

## 已知問題

- 匹配 rubric 未經真實標註校準（T-05）。Live 結果顯示：(1) 地點維度權重僅 15%，修正後 Gurugram 現場職缺仍有 72.8 分（技能分高）——需評估「非目標國家現場 + 需簽證 + 簽證 NOT_SPECIFIED」是否應降為 hard filter 或提高權重；(2) role_fit 權重偏低，"Manager" 類職缺排名偏高；(3) PoC 的 "data" 關鍵字預篩會納入 Data Scientist 類職缺 → 全部列為 Phase 2 校準工作。
- 原創性門檻未校準（T-06）。
- `poc/run_all.py` 的 live 抓取使用 urllib；部分網站在 Windows 需 `truststore`。
- `.gitattributes` 已設 LF；Windows 工作目錄會出現 CRLF 警告（無害）。

## 下一步

見 [`NEXT_STEPS.md`](NEXT_STEPS.md)。阻擋項見 [`OPEN_ITEMS.md`](OPEN_ITEMS.md)（最急：O-01 LinkedIn 資料匯出，期限 2026-12-20）。
