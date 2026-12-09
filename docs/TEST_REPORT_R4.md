# 第四輪測試報告（2026-12-09）

## 1. 自動化測試

`.venv\Scripts\python -m pytest` → **208 passed**（14.6 秒，離線、不需金鑰；第三輪為 134）。

| 檔案 | 數量 | 新增重點 |
|---|---|---|
| test_round4.py | 39 | SSRF、來源探索/獨立性、pipeline 離線 E2E（可續跑/取消/匯出）、去重可復原、OCR 標記、Master Resume 年資與 ATS、異體字偵測、每日流程（續跑/重試/鎖）、rubric-v4 地區、版本與核准失效、STAR v2 |
| test_security_r4.py | 6 | zip bomb、zip 路徑不落地、commit 閘門、公開 gate 擋個資、重新導向到私有 IP、注入來源不能成為主張 |
| test_quality.py | 16 | 品質評估器 9 面向、校準/holdout 一致度（Agent B） |
| test_jd_annotations.py | 6 | 63 筆 JD 標註、dev/test F1 門檻、v1 錯誤回歸（Agent A） |
| test_web.py | 27 | +第四輪頁面、一鍵產生背景工作（MOCK）、狀態標示不誤報 |
| 其他 | 114 | 既有（migration 名單更新為 001–005） |

## 2. 真實環境測試

| 測試 | 結果 |
|---|---|
| Web smoke（真實 DB、實際 uvicorn） | 19 個頁面全部 200；最慢 `/` 1.4 s、`/insights` 1.1 s、`/jobs` 0.45 s；`/healthz` migrations=5；外部 Host 403；跨站 POST 403 |
| Live ATS（Task Scheduler 觸發的每日流程） | 60/60 公司成功；8,964 筆開放職缺（新 450、關閉 630）；評分 8,964 筆（rubric-v4）：通過硬篩 2,130、≥60 分 441、≥75 分 9 |
| 每日流程（pythonw，無視窗） | 271 秒、exit 0：backup 32 s、fetch 119 s、score 118 s、topics 2.6 s（新 9 題）、daily_draft 關閉、reminders；下次 12/10 08:30 |
| 文章 E2E（`claude_cli`，claude-sonnet-5-5，只送公開資料） | 6 篇，5 篇通過全部自動門檻；合計 US$1.16（含重跑與修訂）；明細 `docs/test_articles/README.md` |
| 求職流程 E2E（合成人設 + 3 個真實公開職缺） | 3/3 完成追蹤→客製履歷→求職信（無依據句 0，缺口列出不宣稱）→應徵包 zip→面試題 11–12 題→STAR 回饋；狀態 `preparing`，未投遞 |
| OCR | 合成 PDF：0.973 / 1.0 / 1.0（SequenceMatcher）；真實掃描履歷：2 頁、33 行、0 行低信心（只記錄計數） |
| 去重 | 39 組候選（跨語言 19）→ 高信心自動合併 26、待審 13；方法 rules+embedding |
| Master Resume ATS（T-07） | 中英 × python-docx/docx2txt/pypdf/pdfminer.six 全部通過（章節/職稱/公司/日期/條列/技能召回 1.0、順序正確、異體字 0） |

## 3. 測試中發現並修正的缺陷

| 缺陷 | 發現方式 | 修正 |
|---|---|---|
| 研究摘要以 `personal` 等級送出 → 被公開 provider 擋下 | 第一次真實 E2E | URL 來源標 `public`，貼上文字維持 `personal` |
| 官方文件範例連線字串觸發 egress 阻擋 | MCP 主題 | 抽取後遮蔽為 `<example-…>` |
| 失敗後未 rollback → 後續主題 `database is locked` | 批次產生 | CLI rollback；busy_timeout 30 s |
| `--post` 續跑時以空主題探索來源 | 篇 #2 一直「無來源」 | 使用貼文儲存的主題 |
| GitHub tag 含 `/` 被截斷（404） | LangChain 主題 | 完整 tag + URL 編碼 |
| 圖 DSL 有循環 / 標籤不在貼文中 | 篇 #4/#6 無圖、品質未過 | 驗證錯誤回饋重試 3 次；舊圖不一致時重畫 |
| 編號清單「1.」被當成無引用數字 | 篇 #5 | `split_sentences` 合併清單標記；風險檢查忽略標記 |
| 組合標籤/單複數誤判圖文不一致 | 篇 #1/#4 | consistency 支援 `a / b` 與單複數 |
| vendor 自己的 GitHub org 被算成獨立來源 | 人工抽查篇 #2 | `GITHUB_OWNER_ORG`；獨立性改依組織計算 |
| 中文 PDF 康熙部首、英文 PDF 連字 → ATS 文字錯誤 | ATS 測試 | PMingLiU；關閉 ligatures；報表加異體字檢查 |
| 面試 STAR 不認得「Situation:」標籤（`\b` 在冒號後永不成立） | E2E + 單元測試 | rules-v2 |
| 求職信報表讀錯欄位 | E2E | 改讀 `report` |
| `check_url` 預設 resolver 在 import 時綁定（無法測試重新導向） | 安全測試 | 執行時取用 |

## 4. 已知限制（未修正，誠實列出）

- 篇 #4 經 3 次自動修訂仍未通過（標題被視為無引用產品主張），保留為失敗案例供人工判斷；篇 #2/#4/#5 只有 MongoDB 官方來源（已標 ⚠️）。
- 「LLM 交叉查核」與產生草稿是同一模型家族，不能當作獨立查證；品質評估器的標註資料是合成的（作者自標）。
- 匹配：E2E 中「Billing Support Specialist」對 DBA 人設得 78 分 → 標題相關性偏弱，需要你的偏好標註（T-05）再調整。
- 去重高信心門檻 0.86 只用合成與實際分數分佈判斷，未經你逐筆確認；所有自動合併可在 `/kb/dedupe` 復原。
- OCR 無信心分數（Windows OCR 不提供），低信心為啟發式。
- ATS 測試是 4 個開源擷取器的召回率，不是商業 ATS 實測。
