# AI 求職工具與 AI 個人品牌工具市場研究（2025–2026）

- 研究日期：2026-12-06
- 範圍：AI 履歷、求職 copilot / auto-apply、應徵追蹤、面試 copilot、LinkedIn 內容/代寫、社群排程、LinkedIn 分析
- 驗證狀態：`VERIFIED`（已讀一手來源）/ `PARTIALLY VERIFIED`（一手來源部分支持或僅第三方一致）/ `UNVERIFIED`（僅第三方、互相矛盾）/ `UNKNOWN`
- 個別產品細節與價格見 [`COMPETITOR_ANALYSIS.md`](COMPETITOR_ANALYSIS.md)；來源清單見 [`research/sources/market_content.md`](../../research/sources/market_content.md)。
- 本文件為 AI 協助整理的研究草稿，使用前需人工審閱。

---

## Executive Summary

1. **大部分功能已商品化**：ATS 關鍵字比對、AI 改寫履歷、cover letter 產生、Chrome 擷取職缺 + 看板追蹤、表單 autofill、LinkedIn 貼文 AI 草稿、排程、基本 analytics，幾乎每家都有，價格集中在 **US$20–50/月**（履歷/求職類）與 **US$20–70/月**（LinkedIn 內容類）。自己重做這些沒有差異化價值，但因為我們是單人工具且有嚴格的真實性/保密規則，**部分仍需自建**（因為現成產品不保證不捏造、會把資料送到第三方）。
2. **Auto-apply bot 是高風險類別**：LazyApply（最高 1,500 次/日）、Simplify Autopilot、AIApply、JobCopilot 等都在賣「代你送出申請」。LinkedIn User Agreement §8.2 明文禁止 bots/未授權自動化與瀏覽器外掛爬取（VERIFIED，2025-11-03 版），LinkedIn 也實際提告並使 Proxycurl 於 2025-07 停業（PARTIALLY VERIFIED）。同時市場上的申請量暴增（LinkedIn 官方高層稱比疫情前多約 30%，PARTIALLY VERIFIED），使「海投」的邊際效益下降。**結論：我們不做 auto-apply，這是正確且有差異化的立場。**
3. **LinkedIn 內容工具兩極化**：(a) 走官方 API（Supergrow 自稱 official API；Buffer/Hootsuite 等排程器）；(b) 依賴 Chrome extension 在 linkedin.com 頁面內運作（AuthoredUp、Taplio 的 extension）。Kleo 的舊版 in-LinkedIn extension 據報在 LinkedIn 反對後停止（UNVERIFIED，日期說法不一），Shield 定價頁回 HTTP 402 並有「winding down」說法（UNVERIFIED）。**依賴 extension 的產品有平台風險。**
4. **真正的缺口（對技術專家）**：
   - **證據為本、可追溯的內容**：現有 LinkedIn 工具優化的是 engagement（hook、模板、爆文庫），沒有一家把「每個技術 claim 對應到一手來源」與「只能聲稱已驗證的個人經驗」做成硬性規則。
   - **可解釋的職缺匹配**：多數工具給一個 match score / ATS %，不說明「哪條 JD 要求 ↔ 哪個已驗證經驗」。
   - **簽證感知搜尋**：主流工具未將 visa sponsorship 作為一級、不可推論的狀態欄位（UNKNOWN：未發現有工具以 `CONFIRMED / NOT_SPECIFIED / UNKNOWN` 嚴格區分）。
   - **內容 ↔ 求職閉環**：沒有工具把「我發了什麼技術文」與「我投哪些職缺、面試會被問什麼」連起來（例：針對目標職缺的技能缺口規劃內容主題，再把文章作為面試故事素材）。
5. **建議**：採「本地優先、官方 API only、人工核准」架構；從競品借用 UX 模式（Huntr 的看板、AuthoredUp 的 hook 預覽與 post-type 分析、Supergrow 的 Content DNA/風格檔、Teal 的 keyword 對照），但核心生成管線自建；排程/發布若要做，用 LinkedIn 官方 `w_member_social`（Share on LinkedIn，自助式）或乾脆「複製貼上 + 人工發布」。

---

## 1. 市場分類地圖

| 類別 | 代表產品（2026-12 查核） | 典型功能 | 價格帶（查核日 2026-12-06） | 商品化程度 |
|---|---|---|---|---|
| AI 履歷產生器 | Rezi、Kickresume、Enhancv、Teal、Jobscan | 模板、AI bullet 改寫、ATS 檢查、關鍵字比對、LinkedIn/PDF 匯入 | Rezi Pro $29/月（VERIFIED）；Kickresume $24/月或 $8/月年繳（VERIFIED）；Jobscan Premium $49.95/月（UNVERIFIED，官方頁無法讀取）；Teal+ 約 $29/月（UNVERIFIED，官方頁 403） | 高 |
| 求職 copilot / 自動投遞 | Simplify（Copilot autofill + Autopilot）、LazyApply、AIApply、JobCopilot、Sonara（品牌已易主） | 職缺推薦、autofill、代為送出、每日配額 | LazyApply $99–999/年（VERIFIED，官方頁）；JobCopilot 約 $0.93–1.05/日（PARTIALLY VERIFIED，頁面數字拆字）；Simplify+ $39.99/月（UNVERIFIED） | 高，且法遵風險高 |
| 應徵追蹤 | Huntr、Teal、Simplify、Enhancv | Chrome 擷取、看板、聯絡人、指標 | Huntr Free（100 筆）/ Pro $40/月（VERIFIED） | 很高 |
| 面試 copilot / 練習 | Final Round AI、AIApply Interview Buddy、Yoodli、Google Interview Warmup | 模擬面試、即時答題提示（stealth）、口語回饋 | Final Round Pro $25+/月（VERIFIED）；Yoodli Pro $8/月年繳（VERIFIED）；Interview Warmup 頁面已導向一般文章（PARTIALLY VERIFIED：疑似下線） | 中；**即時面試作弊類有倫理/雇主政策風險** |
| LinkedIn 內容 / 代寫 | Taplio、AuthoredUp、Supergrow、Kleo、EasyGen（已被收購停止註冊） | 爆文庫、AI 草稿、hook 預覽、風格學習、輪播圖 | Taplio $39–199/月（VERIFIED，頁面內有不一致）；AuthoredUp $19.95/月（VERIFIED）；Supergrow $39/月（VERIFIED）；Kleo ~$99/月（UNVERIFIED） | 高 |
| 社群排程 | Buffer、Hootsuite、Typefully、Metricool、Postiz（OSS）、Mixpost（OSS） | 多平台排程、日曆、分析 | Buffer $5/頻道/月（VERIFIED）；Hootsuite $99/月起（VERIFIED）；Postiz Cloud $29/月起、自架開源 AGPL（VERIFIED） | 很高 |
| LinkedIn 分析 | Shield、AuthoredUp、Taplio、Hootsuite、Buffer；LinkedIn 自己的 creator analytics 匯出 | 貼文/受眾分析、最佳時間、CSV 匯出 | Shield 價格 UNVERIFIED（官方頁 HTTP 402） | 中高 |

---

## 2. 市場趨勢（2025–2026）

### 2.1 申請量暴增與「AI 對 AI」軍備競賽 — PARTIALLY VERIFIED
- Fortune（2026-09-30）報導 LinkedIn CEO Dan Shapero 表示求職者送出的申請比疫情前多約 30%，招募者需處理數百到數千名候選人。
- 2025 年中多家媒體轉述 NYT：LinkedIn 每分鐘約 11,000 份申請、年增 45%（數字源自單一報導，原始 LinkedIn 資料未讀到 → PARTIALLY VERIFIED）。
- 平台端也導入 AI：LinkedIn Hiring Assistant（招募端）與 Premium 的申請輔助功能（HR Dive 報導）。
- **含意**：海投的訊噪比惡化；能證明「真實、具體、可驗證能力」的訊號（技術文章、可追溯的專案成果）相對更有價值。這支持我們「內容 ↔ 求職閉環」的方向。

### 2.2 LinkedIn 強化反爬/反自動化執法 — VERIFIED（條款）/ PARTIALLY VERIFIED（執法事件）
- User Agreement（2025-11-03 生效）§8.2：禁止以 "software, devices, scripts, robots… crawlers, browser plugins and add-ons" 爬取，禁止 "bots or other unauthorized automated methods" 存取服務、自動加人或發訊息、製造不實互動。（VERIFIED，已讀官方頁）
- LinkedIn Help「Prohibited software and extensions」：使用第三方爬取或自動化軟體的會員 "risk having their accounts restricted or shut down"。（VERIFIED）
- Proxycurl：LinkedIn 2025-01 提告，Proxycurl 2025-07 停止營運並受永久禁制令（LinkedIn 官方新聞稿 + Social Media Today；PARTIALLY VERIFIED，新聞稿標題已見，全文未逐字讀）。
- ProAPIs：2025-10 遭提告（N.D. Cal. 3:25-cv-08393），結果 UNKNOWN。
- Kleo 的 in-LinkedIn extension 據報因 LinkedIn 反對而停止（第三方評論，日期說法 2025-06 至 2026 初不一 → UNVERIFIED）。Kleo 官網現在自稱 "LinkedIn-approved partner"（VERIFIED 該宣稱存在，未驗證其真實性）。

### 2.3 Auto-apply 類別的穩定性問題
- Sonara 原公司 2024-02-01 停止營運、用戶資料無法取回；品牌後由 BOLD 收購重啟（多個第三方來源一致，但多為競品部落格 → PARTIALLY VERIFIED）。
- EasyGen（LinkedIn 內容工具）官網聲明已被收購、不接受新註冊（VERIFIED）。
- **教訓**：把個人職涯資料放在 SaaS 有供應商消失風險 → 本地 SQLite + 匯出能力是有意義的設計。

### 2.4 LinkedIn 內容工具朝「風格學習 + MCP/API」演進
- Supergrow「Content DNA」、AuthoredUp「Coauthor」與 Analytics API + MCP、Taplio API + LinkedIn MCP（VERIFIED，各官網）。趨勢是讓使用者在自己的 AI 助理中接取分析資料。
- **對我們**：與其整合這些工具，不如直接用 LinkedIn 官方匯出（creator analytics XLSX/CSV）+ 本地分析；不必把資料交給第三方。

### 2.5 面試即時輔助（stealth copilot）
- Final Round AI 標榜 Live Interview CoPilot 與 "Stealth Mode"（VERIFIED，官方定價頁）；AIApply 有 Interview Buddy 即時建議（VERIFIED）。
- 這類工具在多數雇主面試規範下屬不誠實行為（判斷，非引用）。**我們只做事前練習與故事庫，不做即時作答輔助。**

---

## 3. 商品化 vs 真正缺口

### 3.1 已商品化（不要花力氣重新發明 UX，但可能因法遵/隱私需自建簡版）
| 功能 | 誰都有 | 我們的處理 |
|---|---|---|
| ATS 關鍵字比對、match % | Jobscan、Teal、Rezi、Huntr | 自建，但輸出「逐條需求 ↔ 證據」而非單一分數 |
| AI 改寫 bullet / cover letter | 全部 | 自建，受「只用 verified 經驗」約束 |
| 職缺看板追蹤 | Huntr、Teal、Simplify | 自建最小版（SQLite + HTMX 看板）|
| Chrome 職缺擷取 | Huntr、Teal | 不做 extension；用手動貼 JD / 公司 ATS 公開 API（Greenhouse/Lever 等，另案研究）|
| LinkedIn 貼文草稿、hook 模板 | Taplio、AuthoredUp、Supergrow | 自建，強調來源追溯與原創度檢查 |
| 排程 | Buffer、Postiz、Typefully | V1 不做自動發布；「核准後複製貼上」或官方 API |
| 貼文分析 | Shield、AuthoredUp、Taplio | 用 LinkedIn 官方匯出檔（XLSX/CSV）本地分析 |

### 3.2 真正缺口（技術專家視角）
1. **Evidence-grounded / truthful content**：沒有發現任何主流 LinkedIn 內容工具宣稱做 claim→source 驗證或「禁止捏造個人經驗」（UNKNOWN：負面證明，僅能說官網未提及）。爆文庫與模板反而鼓勵改寫他人內容 → 原創度與真實性風險。
2. **Explainable matching**：主流工具展示 match score（Huntr "advanced job matching"、Jobscan match rate），未見逐條解釋與「證據缺口 → 學習/內容計畫」的連結。
3. **Visa-aware search**：主流求職工具未見把 sponsorship 作為四值、不可推論欄位（UNKNOWN）。對海外求職者這是第一層過濾條件。
4. **Content ↔ job loop**：目標職缺技能缺口 → 內容主題 → 發布成效 → 面試故事。市場上「內容工具」與「求職工具」是兩個分開的產品類別（觀察，基於本研究所列產品的功能清單）。
5. **Confidentiality-aware**：DBA/資料工程師的素材常含客戶名、內網、事故細節；現成工具沒有在送 LLM 前做機密分類（UNKNOWN，官網未提及）。

---

## 4. 風險類別：Auto-apply bots

| 風險 | 說明 | 證據 |
|---|---|---|
| 帳號封鎖 | LinkedIn 明文禁止 bot 與自動化外掛，違者帳號受限/關閉 | User Agreement §8.2；Help a1341387（VERIFIED）|
| 法律 | LinkedIn 對爬取業者提告並取得禁制令 | Proxycurl、ProAPIs（PARTIALLY VERIFIED）|
| 品質/聲譽 | 大量低適配申請，招募端以 AI 篩選；送出錯誤資訊無法撤回 | Fortune 2026-09；NBC/eMarketer 報導（PARTIALLY VERIFIED）|
| 真實性 | 自動 tailoring 可能誇大或捏造經歷 | 產品功能描述（AIApply 自動 tailor 並送出 — VERIFIED 功能存在）|
| 供應商存續 | Sonara 停業與資料遺失 | 第三方報導（PARTIALLY VERIFIED）|
| ATS 端條款 | 部分公司 ATS 平台條款也可能限制自動提交 | UNKNOWN（未逐一查核 Greenhouse/Lever/Workday 條款）|

**專案立場**（與 CLAUDE.md 一致）：不做 Easy Apply 自動化、不做任何代送出；所有外送行為需 `approved_at` 與 idempotency key。

---

## 5. 建議

1. **定位**：「技術專家的證據型職涯系統」— 不是又一個 AI 履歷/排程工具。差異化 = 真實性約束 + 可追溯 + 可解釋 + 簽證感知 + 內容求職閉環 + 本地/保密。
2. **借用的 UX 模式**（細節見 COMPETITOR_ANALYSIS）：Huntr 看板與 application packet；Teal/Jobscan 的關鍵字對照表；AuthoredUp 的「see more 前預覽」與依 post type/長度/星期的分析；Supergrow 的風格檔與 first-comment 概念；Yoodli 的語音回饋指標（語速、填充詞）作為面試練習 V2 參考。
3. **不整合任何依賴 LinkedIn extension 或非官方存取的工具**（Taplio extension、AuthoredUp extension、Kleo 舊版）。
4. **可考慮的整合**：無（V1）。若未來要排程，優先自建呼叫官方 Posts API（`w_member_social` 自助式）；Postiz 只作參考（AGPL + Docker/Postgres/Redis/Temporal 依賴不符合我們的 Windows 原生 + SQLite 邊界）。
5. **資料可攜性**：內建匯出（JSON/CSV/Markdown），避免 Sonara 式資料遺失。
6. **待驗證**：Teal、Jobscan、Simplify+、Typefully、Shield、Kleo 的官方價格（官方頁無法以自動方式讀取）；建議使用者以瀏覽器手動確認後更新 COMPETITOR_ANALYSIS。
