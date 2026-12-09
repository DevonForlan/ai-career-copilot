# Current State

> 最後更新：2026-12-09（第四輪）｜階段：**Phase 1–6 + 第四輪（真實文章 E2E、多來源探索、OCR、去重、Master Resume、每日背景流程）**｜追蹤：GitHub Issue #2

## 一句話

本機 Web 後台（`start.bat`，僅 127.0.0.1，繁中介面）。Content Studio 可一鍵從主題自動搜尋公開官方來源，再經研究、英文原創稿、查核、技術圖、繁中對照、審查，最後產生**待你核准**的貼文（Claude Code CLI 真實產生 6 篇，只送公開資料）。履歷部分有本機 OCR、中英去重（可復原）、中英 Master Resume DOCX/PDF，並通過 4 種解析器的 ATS 測試。另有 60 家公司 8,964 筆真實職缺搭配 rules:v2 + rubric-v4、每日背景流程（Task Scheduler + pythonw，無視窗），以及集中顯示「真實 / Mock / 未授權 / 待處理」的 `/ops`。LinkedIn 未授權，官方匯出檔仍未取得。

## 啟動方式

1. 雙擊 `start.bat` → <http://127.0.0.1:8000/>；關閉視窗即停止。
2. 每日流程已註冊：`AI Career Copilot - daily`（每天 08:30，無視窗）；手動：`/ops` 或 `python -m copilot.cli daily`。
3. 完整操作見 [`OPERATIONS_MANUAL.md`](OPERATIONS_MANUAL.md)。

## 頁面

儀表板｜知識庫（去重審核、Master Resume、LinkedIn 匯入）｜職缺｜內容（自動選題＋一鍵產生、背景工作進度）｜應徵紀錄｜履歷｜洞察｜求職教練｜寄件匣｜Premium｜整合｜**營運**（狀態標示、每日流程、日誌、背景工作）｜設定

## 真實 vs Mock（2026-12-09）

| 整合 | 狀態 |
|---|---|
| Greenhouse / Lever / Ashby 公開 API | **真實**：60/60 公司，8,964 筆開放職缺（每日流程實測） |
| 公開來源探索（官方 sitemap、GitHub Releases、arXiv、RSS） | **真實**：SSRF 防護、白名單、獨立性判斷 |
| 內容產生 LLM（公開資料） | **真實**：`claude_cli`（claude-sonnet-5-5），6 篇共 US$1.16；每月上限 US$5 |
| 私人資料 LLM（履歷/求職信潤飾） | **MOCK/本機規則**（不送外部 LLM；可選 Ollama，未安裝） |
| OCR | **真實**：Windows 內建 OCR（本機） |
| 去重 embedding | **真實**：本機 ONNX 模型（離線） |
| LinkedIn 發文 / 圖片上傳 | **未授權**；dry run + MockTransport；從未呼叫 LinkedIn API |
| LinkedIn 資料匯出 | **待處理**（下載資料夾與 private/ 皆無） |
| Gmail | **Mock**；Calendar 以 .ics（真實可用） |

## 最新測試結果

詳見 [`TEST_REPORT_R4.md`](TEST_REPORT_R4.md)。

- `pytest` → **208 passed**（第三輪 134）
- Web smoke：19 頁 200；外部 Host / 跨站 POST 403；migrations 5
- 每日流程（排程觸發）：271 秒、exit 0；評分後通過硬篩 2,130、≥60 分 441、≥75 分 9
- 文章 E2E：6 篇，5 篇通過全部自動門檻；3 篇有 2 個獨立組織來源
- 求職流程 E2E：3 個真實職缺（合成人設），未投遞
- Master Resume ATS：中英 × 4 解析器全部通過

## 已知問題

- 篇 #4 未通過自動門檻（保留）；篇 #2/#4/#5 只有 MongoDB 官方來源。
- 去重高信心自動合併 26 組未經你確認（可復原）；13 組待審。
- Master Resume 全部依未驗證紀錄；年資 6.0 年（全職）為計算值，待你確認。
- 匹配仍缺你的偏好標註（T-05）；E2E 顯示標題相關性偏弱（客服/帳務類職缺分數偏高）。
- LLM 交叉查核不是獨立查證；品質評估器以合成資料校準。

## 下一步

見 [`NEXT_STEPS.md`](NEXT_STEPS.md)；逐項狀態見 [`OPEN_ITEMS.md`](OPEN_ITEMS.md) §A0。
