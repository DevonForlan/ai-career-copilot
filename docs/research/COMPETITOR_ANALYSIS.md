# 競品分析（AI 求職 / LinkedIn 內容 / 排程 / 分析）

- 研究日期與價格查核日：**2026-12-06**（除另有註明）
- 方法：優先讀官方網站與定價頁（WebFetch）；官方頁無法讀取（403/402/JS 動態載入）時，使用第三方來源並標 `UNVERIFIED`。未註冊任何服務。
- 狀態：`VERIFIED` / `PARTIALLY VERIFIED` / `UNVERIFIED` / `UNKNOWN`
- Verdict 定義（對本專案）：
  - **ADOPT**：直接拿來用
  - **INTEGRATE**：透過其 API/匯出接入
  - **ADAPT**：fork/改造其開源程式碼
  - **REFERENCE**：只借鑑設計/UX 模式
  - **REBUILD**：此功能我們自建（因法遵/隱私/真實性要求）
  - **REJECT**：不使用、不仿效
- AI 協助整理之研究草稿，價格與功能隨時變動，使用前需人工審閱。

---

## Executive Summary

- **沒有任何一個產品適合 ADOPT 或 INTEGRATE**。原因：(1) 我們的硬規則禁止把機密/未驗證內容送給第三方、禁止非官方 LinkedIn 存取；(2) 多數 LinkedIn 內容工具依賴 Chrome extension（AuthoredUp、Taplio extension）或整合方式不透明；(3) 單人工具不值得每月 $20–200 訂閱只為了少數功能。
- **REFERENCE 價值最高**：Huntr（看板 + application packet + 免費額度設計）、Teal/Jobscan（關鍵字對照）、AuthoredUp（hook/see-more 預覽、post-type 分析、CSV 匯出、LinkedIn archive 匯入）、Supergrow（Content DNA 風格檔、PostCast 訪談式取材、first-comment）、Yoodli（口語回饋）、GPT Researcher / STORM（研究引擎設計）。
- **REJECT**：所有 auto-apply 產品（LazyApply、JobCopilot、AIApply Auto-Apply、Simplify Autopilot、Sonara）與即時面試作弊功能（Final Round AI Live CoPilot/Stealth、AIApply Interview Buddy）。
- **開源**：Postiz（AGPL-3.0，43k★，2026-12-04 仍活躍）與 Mixpost（MIT，Laravel/PHP）技術棧都不符合我們的邊界 → REFERENCE（看其 LinkedIn provider 實作與 token refresh 流程）。GPT Researcher（Apache-2.0，活躍）與 STORM（MIT，2025-09 後無 push）→ REFERENCE/選擇性 ADAPT 其設計，不直接引入依賴。

---

## 1. 比較矩陣（摘要）

| 產品 | 類別 | LinkedIn 整合方式 | 起價（查核 2026-12-06） | 價格狀態 | ToS 風險 | Verdict |
|---|---|---|---|---|---|---|
| Teal | 履歷 + 追蹤 | Chrome extension（擷取職缺；據第三方）| Teal+ 約 $29/30 天（第三方多數說法；另有 $9/週、$13/週等）| UNVERIFIED（官方頁 403）| 低–中 | REFERENCE |
| Huntr | 追蹤 + 履歷 | Chrome Job Clipper；頁面無 LinkedIn 專屬功能 | Free；Pro $40/月、$90/季、$160/半年 | VERIFIED | 低 | REFERENCE |
| Simplify | 求職 copilot + autopilot | Browser extension autofill；Autopilot 代送 | Copilot 免費；Simplify+ $39.99/月（第三方）| 功能 VERIFIED / 價格 UNVERIFIED | 中–高（Autopilot）| REFERENCE（追蹤/autofill UX）；REJECT（Autopilot）|
| Jobscan | ATS 比對 | 有 LinkedIn 優化功能（第三方）| Premium $49.95/月、$89.95/季（第三方）| UNVERIFIED（官方 app 頁無法讀取）| 低 | REFERENCE |
| Rezi | 履歷 | 未見 | Pro $29/月或 $57/季；Lifetime $149 | VERIFIED | 低 | REFERENCE |
| Kickresume | 履歷 | LinkedIn 匯入（Premium 功能）| $24/月；$54/季；$96/年 | VERIFIED | 低 | REFERENCE |
| Enhancv | 履歷 + 追蹤 | Chrome extension（追蹤）| Pro 價格頁顯示錯誤（"€NaN"）| UNKNOWN | 低 | REFERENCE |
| LazyApply | Auto-apply | Chrome extension，代送多平台 | $99/年（15 次/日）、$149/年（150）、$999/年（1,500）| VERIFIED | **高** | REJECT |
| Sonara | Auto-apply | — | — | 原公司 2024-02 停業，品牌由 BOLD 收購重啟（PARTIALLY VERIFIED）；sonara.ai 探測連線失敗 | 高 | REJECT |
| JobCopilot | Auto-apply | 未說明投遞目標平台 | 約 $0.93/日（Premium）、$1.05/日（Elite）| PARTIALLY VERIFIED（頁面數字被拆字）| **高** | REJECT |
| AIApply | 全方位 + auto-apply | 未說明 | 官方頁未列價；Auto-Apply 以 credits 計 | UNKNOWN | **高**（auto-apply、Interview Buddy）| REJECT（auto-apply）；REFERENCE（免費小工具清單）|
| Final Round AI | 面試 copilot | 無 | Free；Pro $25+/月 | VERIFIED | 高（Live CoPilot + Stealth Mode 用於真實面試）| REJECT（即時輔助）；REFERENCE（JD → prep checklist、AI debrief）|
| Yoodli | 口語/面試練習 | 無 | Free 5 次；Pro $8/月年繳；Advanced $20/月年繳 | VERIFIED | 低 | REFERENCE |
| Google Interview Warmup | 面試練習 | 無 | 免費（歷史）| 舊網址現導向一般「interview tips」文章 → 疑似下線（PARTIALLY VERIFIED）| 低 | REFERENCE（概念）|
| Taplio | LinkedIn 內容 | 免費 Chrome extension（在 LinkedIn 內顯示統計/回覆）；另有 Taplio API + LinkedIn MCP；官方 API 未提及 | Starter $39 / Growth $69 / Pro $199（同頁另列 $32/$49/$149）| VERIFIED（含頁內不一致）| 中–高（extension、"automated lead outreach"）| REFERENCE |
| AuthoredUp | LinkedIn 寫作 + 分析 | **Chrome extension**（排程、歷史收集需 extension）；Analytics API + MCP；LinkedIn archive 匯入；CSV 匯出 | Individual $19.95/月或 $199.50/年 | VERIFIED | 中（extension）| REFERENCE（強）|
| Supergrow | LinkedIn 內容 + 排程 | 官網自稱 "connects through LinkedIn's official API" | Pro $39/月（年繳 $31）| VERIFIED（宣稱）| 低–中 | REFERENCE |
| EasyGen | LinkedIn 內容 | 不明 | — | 官網：已被收購、不收新註冊（VERIFIED）| — | REJECT（停止）|
| Kleo | LinkedIn 內容 | 官網稱 "LinkedIn-approved partner"、"Connect LinkedIn"；舊 extension 據報停止 | 約 $99/月（第三方）；官網未列價 | UNVERIFIED | 中 | REFERENCE |
| Buffer | 排程 | 官方發布（profile + page 自動發布、基本分析）| Free 3 頻道；Essentials $5/頻道/月；Team $10/頻道/月 | VERIFIED | 低 | REFERENCE（必要時可 ADOPT 作手動替代）|
| Hootsuite | 排程（企業）| LinkedIn profile + page 分析（help center）| Essentials $99/月（年繳 $69）| VERIFIED（價格）/ PARTIALLY（LinkedIn）| 低 | REJECT（過重、過貴）|
| Typefully | 排程（X/LinkedIn）| 支援 LinkedIn cross-post（legacy plan 頁）| Creator 約 $99/年（第三方 2026-10）| UNVERIFIED | 低 | REFERENCE（寫作 UX）|
| Metricool | 排程 + 分析 | LinkedIn 不在 Free；Starter 起含 | Starter €16/月起（年繳推測）| VERIFIED（價格表）/ 方案頻率標示不清 | 低 | REJECT |
| Shield | LinkedIn 分析 | 不明（歷史上為 extension/授權連線，UNVERIFIED）| $8–25/月/profile（第三方說法分歧）| UNVERIFIED；官方定價頁回 **HTTP 402**，第三方稱 "winding down" | 中 | REJECT（存續性不明）|
| Postiz（OSS）| 排程 | 自建各平台開發者 app（官方 API）| 自架開源；Cloud $29/月起 | VERIFIED | 低 | REFERENCE |
| Mixpost（OSS）| 排程 | Lite 是否含 LinkedIn 未明（Pro 含全平台）| Lite 免費；自架 Pro $299 一次性（頁面）；Cloud $29/月起 | VERIFIED（價格）/ UNKNOWN（Lite LinkedIn）| 低 | REFERENCE |

---

## 2. 個別產品卡片

### 2.1 求職 / 履歷類

#### Teal — https://www.tealhq.com
- **核心功能**：免費履歷產生器、職缺追蹤、Chrome extension、Teal+ 的 AI 與關鍵字比對（第三方描述；官方頁 403 無法讀取）。
- **LinkedIn 整合**：Chrome extension 從職缺頁擷取（第三方，UNVERIFIED）。
- **價格**：Teal+ 多數第三方稱 $13/週、$29/30 天、$79/90 天；亦有 $9/週、$179/年說法 → **UNVERIFIED**（2026-12-06）。
- **隱私**：未讀到官方隱私政策（UNKNOWN）。
- **借鑑**：JD 關鍵字 ↔ 履歷對照表、多版本履歷管理。
- **Verdict：REFERENCE**

#### Huntr — https://huntr.co
- **核心功能**：Free：無限 base resume、2 份 tailored resume、追蹤 100 筆、Chrome Job Clipper、Map View、無限 autofill、聯絡人管理；Pro：無限 tailored resume、application packet、AI cover letter、進階 match/scoring（spellcheck、outcomes and metrics）、進階指標。
- **LinkedIn 整合**：定價頁未描述 LinkedIn 專屬功能（VERIFIED）。
- **價格**：Free $0；Pro $40/月、$90/季（$30/月）、$160/半年（$26.66/月）— **VERIFIED 2026-12-06**。
- **借鑑**：看板 + Map View、「application packet」（履歷 + cover letter + 筆記綁一個職缺）、resume scoring 的「outcomes and metrics」檢查（但我們改為「是否有 verified 證據」檢查）。
- **Verdict：REFERENCE**

#### Simplify — https://simplify.jobs
- **核心功能**：職缺板與 AI 推薦、Copilot extension autofill（使用者自己按送出）、Autopilot（代為申請，用 credits）、追蹤器（VERIFIED 首頁）。
- **價格**：Simplify+ $19.99/週、$39.99/月、$89.99/季，含每週 20 Autopilot credits（單一第三方 → UNVERIFIED）。
- **ToS 風險**：Autopilot 屬代送出；Copilot 為人工送出前的 autofill，風險較低。
- **借鑑**：「autofill 但人工送出」的分界線正好對應我們的 human-approval 原則。
- **Verdict：REFERENCE（追蹤/表單資料模型）；REJECT（Autopilot）**

#### Jobscan — https://www.jobscan.co
- **核心功能**：履歷 vs JD match rate、LinkedIn 個人檔案優化（第三方）。
- **價格**：Premium $49.95/月、$89.95/季；免費每月 5 次掃描（多個第三方一致，官方 `app.jobscan.co/plan` 無法讀取 → UNVERIFIED）。
- **借鑑**：hard skills / soft skills / 職稱 對照分類。
- **Verdict：REFERENCE**

#### Rezi — https://www.rezi.ai
- **價格**：Free（1 份履歷、3 次 PDF）；Pro $29/月或每 3 個月 $57；Lifetime $149 一次性；30 天退款 — **VERIFIED**（頁面對 Lifetime 是否含全部 AI 工具自相矛盾）。
- **借鑑**：Rezi Score（內容/格式/優化分項）。
- **Verdict：REFERENCE**

#### Kickresume — https://www.kickresume.com
- **價格**：Free；$24/月；$54/季（$18/月）；$96/年（$8/月）；14 天退款 — **VERIFIED**。
- **功能**：AI Writer、ATS checker、LinkedIn 與 PDF 匯入、個人網站模板。
- **Verdict：REFERENCE**

#### Enhancv — https://enhancv.com
- **功能**：AI 履歷回饋、tailoring、多語翻譯、追蹤器 + Chrome extension。
- **價格**：Free 7 天；Pro 季付價格頁顯示 "€NaN" → **UNKNOWN**。
- **Verdict：REFERENCE**

#### LazyApply — https://lazyapply.com
- **功能**：宣稱單擊跨平台（Greenhouse、Dice、Indeed、ZipRecruiter）提交、Job GPT autofill；需 Gmail 啟用（VERIFIED 定價頁）。
- **價格**：Basic $99/年（15 申請/日）、Premium $149/年（150/日）、Ultimate $999/年（1,500/日）— **VERIFIED 2026-12-06**。
- **ToS 風險：高**（大量自動提交；LinkedIn 未列於頁面，但類別本身與 §8.2 精神衝突）。
- **Verdict：REJECT**

#### Sonara — https://sonara.ai
- **狀態**：原公司 2024-02-01 停止營運、用戶失去資料；BOLD 2024 年中收購品牌重啟（多個第三方一致 → PARTIALLY VERIFIED）。本次 curl 探測 sonara.ai 連線失敗（000）。目前是否正常營運：**UNKNOWN**。
- **Verdict：REJECT**（案例：SaaS 存續與資料可攜性風險）

#### JobCopilot — https://jobcopilot.com
- **功能**：自動申請、儲存待審、追蹤、AI 履歷/求職信/模擬面試；Elite 含「每份申請 tailor 履歷」與聯絡 hiring manager 的 credits。
- **價格**：Premium 約 $0.93/日（1 copilot、20 matches/日）、Elite 約 $1.05/日（3 copilots、50/日）— 頁面數字被拆字，**PARTIALLY VERIFIED**。
- **Verdict：REJECT**

#### AIApply — https://aiapply.co
- **功能**：履歷、求職信、Auto-Apply（credits，可先審稿）、Interview Buddy（面試中即時建議）、多種免費小工具（VERIFIED 定價頁）。
- **價格**：官方頁未列數字 → **UNKNOWN**。
- **Verdict：REJECT（Auto-Apply、Interview Buddy）**；REFERENCE（follow-up email、薪資計算等小工具清單作為功能靈感）

### 2.2 面試類

#### Final Round AI — https://www.finalroundai.com
- **功能/價格**：Free（Goals、JD 解析與準備清單、桌面 app）；Pro $25+/月：無限 Live Interview CoPilot、Stealth Mode、自動 AI debrief、模擬面試、螢幕擷取輔助 — **VERIFIED**。
- **風險**：Live CoPilot + Stealth Mode 用於真實面試，違反面試誠信（判斷）；也可能把面試內容（含雇主機密題目）上傳第三方。
- **借鑑**：「JD → prep checklist」與「面試後 debrief」流程（我們做成手動輸入的事後回顧）。
- **Verdict：REJECT（即時輔助）；REFERENCE（prep checklist、debrief）**

#### Yoodli — https://yoodli.ai
- **價格**：Starter 免費 5 次（資料可能用於改進平台）；Pro $8/月年繳（每週 10 次）；Advanced $20/月年繳（無限、資料不用於訓練）— **VERIFIED**。
- **借鑑**：隱私分級（付費才排除訓練）提醒我們：本地錄音轉錄優先；回饋指標（語速、填充詞、STAR 結構）。
- **Verdict：REFERENCE**

#### Google Interview Warmup
- **狀態**：`grow.google/certificates/interview-warmup/` 與 `grow.google/interview-warmup/` 皆導向一般「interview tips」文章；Grow with Google 頁改推 Gemini Live 模擬面試 → **疑似已下線（PARTIALLY VERIFIED）**。
- **Verdict：REFERENCE**（概念：免費、題庫 + 轉錄 + 關鍵詞洞察）

### 2.3 LinkedIn 內容 / 代寫類

#### Taplio — https://taplio.com
- **功能**：排程、分析（post/audience/engagement、月報 email）、AI 寫作、回覆/留言輔助、Pro 含 "automated lead outreach"；Zapier；Taplio API 與 LinkedIn MCP。
- **LinkedIn 整合**：免費 Chrome extension 在 LinkedIn 內提供統計與 smart replies；頁面稱 Taplio "behaves exactly like a real LinkedIn user would"，未提官方 API（VERIFIED 文字；機制 UNKNOWN）。
- **價格**：Starter $39、Growth $69、Pro $199（月付）；同頁比較區另列 $32/$49/$149 — **VERIFIED（頁內不一致）**。
- **風險**：extension + 自動化外聯 → 與 §8.2「自動化、驅動不實互動」條款高度相關。
- **Verdict：REFERENCE（爆文分析概念）；不整合**

#### AuthoredUp — https://authoredup.com
- **功能**：編輯器（hook/格式預覽）、排程（需 extension）、日曆、依 post type/星期/長度/可讀性分析、進階指標（saves、sends、reach、profile views）、**LinkedIn data archive 匯入、CSV 匯出**、Analytics API + MCP。
- **LinkedIn 整合**：核心依賴 Chrome extension（VERIFIED）；是否用官方 API 未說明。
- **價格**：Individual $19.95/月或 $199.50/年；Business 每 profile 計價；14 天試用；Coauthor 50 credits — **VERIFIED**。
- **借鑑（強）**：see-more 前文字預覽、post-type × 長度 × 星期的分析維度、從 LinkedIn 官方 archive 匯入歷史貼文（**合規做法**，我們直接採用此資料路徑）、基於自身歷史的發文時段熱圖。
- **Verdict：REFERENCE**

#### Supergrow — https://www.supergrow.ai
- **功能**：Content DNA（風格）、PostCast AI 訪談取材、內容再利用（YouTube/文章/PDF）、排程、first-comment、carousel maker、Engage、分析與週報、MCP。
- **LinkedIn 整合**：官網聲明 "connects through LinkedIn®'s official API"（VERIFIED 宣稱；具體 scope UNKNOWN）。
- **價格**：Pro $39/月（年繳 $31）；Teams $199/月；7 天試用 — **VERIFIED**。
- **借鑑**：「訪談式取材」→ 我們的 knowledge base 補充流程（系統問問題，使用者回答成為 verified 經驗紀錄）；風格檔；carousel（PDF document post）產生。
- **Verdict：REFERENCE**

#### EasyGen — https://easygen.io
- **狀態**：官網「已被收購，不接受新註冊」（VERIFIED）。其 EasyTrend 宣稱從 Reddit、X、Google、Bing、Perplexity「scrape」熱門主題。
- **Verdict：REJECT**（停止服務；scraping 做法不符合我們規則）

#### Kleo — https://kleo.so
- **功能**：爆文靈感板、改寫、分析、每日待辦、排程、互動輔助；官網自稱 "LinkedIn-approved partner"。
- **價格**：官網未列；第三方稱 $99/月單一方案、無試用 → **UNVERIFIED**。
- **歷史**：舊版 in-LinkedIn extension 據報因 LinkedIn 反對而停止，現 extension 僅作網頁剪藏（第三方，日期矛盾 → UNVERIFIED）。
- **Verdict：REFERENCE**（案例：extension 型產品的平台風險）

### 2.4 社群排程類

#### Buffer — https://buffer.com
- **價格**：Free（3 頻道、每頻道 10 則排程、30 天 insights）；Essentials $5/頻道/月（$60/年）；Team $10/頻道/月 — **VERIFIED**（FAQ 年繳折扣描述與標價不一致）。
- **LinkedIn**：Page 與個人 profile 皆支援自動發布與基本分析；個人 profile 無進階分析（VERIFIED）。
- **Verdict：REFERENCE**（若使用者想要零開發的排程，Buffer Free 是合規的手動替代方案，但會把貼文內容交給第三方 — 只限已核准、非機密的最終稿）

#### Hootsuite — https://www.hootsuite.com
- **價格**：Essentials $99/月（年繳 $69）、Standard $149、Professional $299、Advanced $499 — **VERIFIED**。
- **LinkedIn**：help center 說明 Page 與 Profile 指標（profile 指標限部分方案）（PARTIALLY VERIFIED）。
- **Verdict：REJECT**（企業級、成本不合理）

#### Typefully — https://typefully.com
- **價格**：官方頁以 JS 載入未能讀取；第三方（2026-10）稱 Free / Creator $99/年 / Business / Enterprise → **UNVERIFIED**。
- **LinkedIn**：legacy 方案頁顯示 Creator/Team 有 LinkedIn cross-post（PARTIALLY VERIFIED）。
- **Verdict：REFERENCE**（極簡寫作編輯器 UX）

#### Metricool — https://metricool.com
- **價格**：Free（1 brand、不含 LinkedIn）；Starter €16/月起；Advanced €43/月起（未含 VAT；月/年繳標示不清）— **VERIFIED（價格表）**。
- **Verdict：REJECT**

### 2.5 LinkedIn 分析類

#### Shield — https://www.shieldapp.ai
- **狀態**：定價頁 `https://www.shieldapp.ai/pricing` 以 curl 與 WebFetch 皆回 **HTTP 402 Payment Required**（2026-12-06 實測）。第三方價格說法：$8/$16/$25 三階，或 $25 單一方案；AuthoredUp 的比較文提到 "Shield winding down" → **UNVERIFIED**。
- **Verdict：REJECT**（存續性不明）。替代：LinkedIn 官方 creator analytics 匯出（XLSX；post performance CSV）+ 本地分析。

### 2.6 開源

| 專案 | License | ★（2026-12-06） | 最後 push | 最新 release | 技術棧 | 與我們的相容性 | Verdict |
|---|---|---|---|---|---|---|---|
| [Postiz](https://github.com/gitroomhq/postiz-app) | AGPL-3.0 | 43,157 | 2026-12-04 | v2.26.1（2026-12-01）| Next.js、NestJS、Prisma/Postgres、Redis、Temporal、Docker | 不符（Docker、Node、Postgres；AGPL）| REFERENCE（LinkedIn provider 的 OAuth/token refresh/發布流程）|
| [Mixpost](https://github.com/inovector/mixpost) | MIT | 3,989 | 2026-03-16 | — | Laravel/PHP、Vite | 不符（PHP）| REFERENCE |
| [GPT Researcher](https://github.com/assafelovic/gpt-researcher) | Apache-2.0 | 31,080 | 2026-11-28 | v3.8.0（2026-11-09）| Python 3.12+；planner/executor/publisher；支援本地文件 | 部分相容（Python）；但依賴龐大 | REFERENCE；可選擇性 ADAPT 其 planner→sub-question→source summary→report 流程 |
| [STORM](https://github.com/stanford-oval/storm) | MIT | 32,014 | 2025-09-30 | v1.1.0（2025-01-23）| Python（`knowledge-storm`）、litellm、多種 retriever（含 VectorRM）| 部分相容；維護放緩 | REFERENCE（perspective-guided question asking、outline-first 寫作）|
| LinkedIn post generator repos（如 shnai0/linkedin-post-generator 232★ 無 license、2023 停更；AgriciDaniel/linkedin-content-creator 109★ MIT 2026-04；NvkAnirudh/LinkedIn-Post-Generator 23★ MIT，MCP server）| 多數無 license 或小型 | — | — | — | 多為 prompt 包裝 | 無重用價值；無 license 的不可複製程式碼 | REJECT |

---

## 3. 我們該借鑑什麼（彙整）

| 模式 | 來源 | 我們的實作方式 |
|---|---|---|
| 職缺看板 + application packet | Huntr | SQLite `applications` + HTMX 看板；packet = tailored resume + cover letter + evidence map |
| JD 關鍵字對照 | Teal、Jobscan、Rezi | 逐條 requirement ↔ verified evidence 表，缺口標紅並可生成「內容/學習計畫」 |
| Autofill 但人工送出 | Simplify Copilot | 只產生「可複製欄位」，絕不自動提交 |
| see-more 預覽、格式預覽 | AuthoredUp | 草稿頁顯示前約 210 字元（可設定）的折疊預覽 |
| LinkedIn archive 匯入、CSV 匯出 | AuthoredUp | 從 LinkedIn 官方資料匯出與 creator analytics 匯出檔匯入 |
| 依 post type / 長度 / 星期分析 | AuthoredUp、Hootsuite | A7 分析模組，但標示樣本數與不確定性 |
| 風格檔（Content DNA）| Supergrow、EasyGen | 從使用者寫作樣本萃取 style profile（見 CONTENT_AUTOMATION_RESEARCH）|
| 訪談式取材 | Supergrow PostCast | 系統對使用者提問 → 回答存成 `verified` 經驗紀錄（需使用者確認）|
| JD → prep checklist、debrief | Final Round AI | 面試準備模組（事前/事後，不做即時）|
| 隱私分級 | Yoodli | 預設不送外部；本地優先 |
| 研究引擎 | GPT Researcher、STORM | planner → 子問題 → 來源摘要 → 有引用的 brief |

---

## 4. 未驗證項目清單（建議人工以瀏覽器確認）

1. Teal+ 官方價格（tealhq.com/pricing 回 403）
2. Jobscan 官方價格（app.jobscan.co/plan 無內容）
3. Simplify+ 官方價格與 Autopilot credits
4. Typefully 現行方案
5. Shield 是否仍營運（定價頁 402）
6. Kleo 價格與 LinkedIn 連線機制（是否為官方 API partner）
7. Supergrow 官方 API 宣稱的具體 scope
8. Sonara 目前是否營運
9. Mixpost Lite 是否支援 LinkedIn
