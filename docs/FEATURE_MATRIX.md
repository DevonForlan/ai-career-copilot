# Feature Matrix

優先度：**P0** 核心必要（MVP）／**P1** 高價值／**P2** 進階／**P3** 未來擴充。
整合方式：OFFICIAL_API／PUBLIC_API（免金鑰公開 API）／EXPORT（官方資料匯出）／MANUAL／ASSISTED（系統產生草稿或清單，使用者手動完成）／EQUIVALENT（自建等效功能）／N/A。
PoC：✅ 已有可執行 PoC 與測試；◐ 部分；— 未做。

## Module A — Content Studio

| 功能 | 優先度 | 整合 | Phase | PoC |
|---|---|---|---|---|
| 手動選題 + 內容支柱標籤 | P0 | — | 3 | — |
| 選題推薦（技能缺口、release notes、歷史成效、去重） | P1 | PUBLIC_API（RSS/GitHub/arXiv） | 3 | — |
| 來源白/黑名單、可信度評分、primary/secondary | P0 | — | 3 | ◐（評分規則 + 來源清單） |
| Research brief：claim ↔ 逐字引文驗證 | P0 | LLM | 3 | ✅ |
| 英文草稿生成（風格 profile） | P0 | LLM | 3 | ◐（mock） |
| 查核：未解析引用、未引用數字、第一人稱經歷宣稱 | P0 | — | 3 | ✅ |
| 機密審查（regex + denylist） | P0 | — | 1/3 | ✅ |
| 原創性審查（n-gram + 最長共同字串） | P0 | — | 3 | ✅ |
| 繁中對照翻譯 | P1 | LLM | 3 | — |
| 程式化技術圖（SVG/Mermaid/DOT）+ 圖文一致性 | P0 | — | 3 | ✅ |
| 技術摘要卡（Pillow/SVG 模板） | P1 | — | 3 | — |
| AI 生成抽象封面 | P3 | 圖片 API | 9 | — |
| 人工核准（hash 綁定） | P0 | — | 3 | ✅ |
| LinkedIn OIDC 授權 | P0 | OFFICIAL_API | 4 | ✅（mock） |
| 發布文字/圖片貼文 | P0 | OFFICIAL_API（w_member_social） | 4 | ✅（mock） |
| 發布 PDF 文件（carousel） | P1 | OFFICIAL_API | 4 | — |
| 冪等 outbox / backoff / 人工對帳 | P0 | — | 4 | ✅ |
| 排程「提醒後按下發布」 | P0 | — | 4 | ◐ |
| 排程全自動發布 | P2（合規待決） | OFFICIAL_API | 4 | ✅（程式支援，預設關閉） |
| 文章成效：手動輸入 / CSV | P1 | MANUAL / EXPORT | 4 | — |
| 文章成效 API | N/A | Partner-only（Community Management API） | — | — |

## Module B — Job Discovery

| 功能 | 優先度 | 整合 | Phase | PoC |
|---|---|---|---|---|
| Greenhouse / Lever / Ashby 抓取 | P0 | PUBLIC_API | 2 | ✅（live） |
| SmartRecruiters / Recruitee / Workable | P1 | PUBLIC_API | 2 | ◐（研究已探測） |
| Remote 平台 API（Remotive / Himalayas / Jobicy 等） | P2 | PUBLIC_API（注意條款） | 2 | ◐（研究已探測） |
| Workday | P3 | 無官方公開 API | — | — |
| LinkedIn / Indeed 職缺爬取 | ✖ 不做 | — | — | — |
| 標準化 + 跨來源去重 + 冪等 upsert | P0 | — | 2 | ✅ |
| 搜尋條件設定（國家/職稱/簽證/黑白名單…） | P0 | — | 2 | ✅（資料結構） |
| 規則式 JD 解析（技能必要/加分、年資、職級） | P0 | — | 2 | ✅ |
| LLM 輔助 JD 抽取（證據驗證） | P1 | LLM | 2 | ✅（驗證器） |
| 簽證/搬遷四態分類 | P0 | — | 2 | ✅ |
| 可解釋評分 rubric-v1 | P0 | — | 2 | ✅ |
| 人工標註集 + 校準 | P1 | — | 2 | — |
| 公司研究（官網/部落格/EDGAR/GitHub/新聞） | P1 | PUBLIC_API | 7 | — |
| 簽證擔保名單（UK/NL/US 公開資料） | P1 | PUBLIC_API / 公開資料檔 | 7 | — |
| 市場統計（技能需求、薪資揭露） | P1 | — | 9 | ✅（SQL view） |

## Module C — Application Studio

| 功能 | 優先度 | 整合 | Phase | PoC |
|---|---|---|---|---|
| 主履歷 KB（證據/驗證/可見度） | P0 | — | 1 | ✅（schema） |
| LinkedIn 官方匯出匯入 | P0 | EXPORT | 1 | — |
| 依 JD 選取/排序 verified 條目 | P0 | — | 5 | ✅ |
| LLM 改寫 + 改寫真實性檢查 | P1 | LLM | 5 | ✅（檢查器） |
| DOCX 輸出（ATS 友善） | P0 | — | 5 | ✅ |
| PDF 輸出 | P0 | — | 5 | — （方案見研究） |
| 真實性報告 / 修改前後差異 | P0 | — | 5 | ✅ |
| Cover letter / Recruiter message / 申請問答草稿 | P1 | LLM | 5 | — |
| 求職追蹤（手動） | P0 | — | 5 | ✅（schema） |
| Email 分類（提議、單調、冪等） | P1 | Gmail readonly | 6 | ✅（規則 + fixture） |
| Calendar 面試事件 | P2 | Google Calendar API | 6 | — |

## Module D — Premium Intelligence

| 功能 | 優先度 | 整合 | Phase |
|---|---|---|---|
| 訂閱方案設定（不預設方案） | P0 | MANUAL | 1 |
| Premium 功能分類矩陣（27 項） | P0（文件） | — | 0 ✅ |
| Profile viewers / search appearances 每週手動輸入 | P1 | MANUAL | 7 |
| Job fit / Top applicant 等效功能 | P0 | EQUIVALENT（= Module B） | 2 |
| InMail 額度帳本 + 對象排序 + 草稿 | P1 | ASSISTED | 7 |
| Profile 優化建議（Headline/About/Skills） | P1 | ASSISTED | 7 |

## Module E–H

| 功能 | 優先度 | Phase |
|---|---|---|
| 技能缺口 → 學習計畫 | P1 | 8 |
| 匯入 mongodb-dba-trainer 進度 | P2 | 8 |
| JD 題庫 + STAR（綁 verified 故事） | P1 | 8 |
| 文字模擬面試 + rubric 評分 | P2 | 8 |
| 語音模擬面試（本機 Whisper） | P3 | 10 |
| 人脈 CRM + follow-up 提醒 + 草稿 | P1 | 7 |
| 職涯漏斗/回覆率/履歷版本分析 | P1 | 9 |
