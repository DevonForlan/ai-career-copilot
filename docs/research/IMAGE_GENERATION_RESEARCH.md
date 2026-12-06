# 技術視覺與圖片生成研究

- 檢查日期：2026-12-06
- 狀態標記：`VERIFIED`、`PARTIALLY VERIFIED`、`UNVERIFIED`、`UNKNOWN`
- 來源清單：[`research/sources/ai_cost_image.md`](../../research/sources/ai_cost_image.md)
- 本機 probe：[`research/benchmarks/visual_tooling_probe.md`](../../research/benchmarks/visual_tooling_probe.md)
- 範圍限制：這裡的 Playwright 只用來**把我們自己的 HTML 轉成圖片**。依照 CLAUDE.md 硬規則，不得拿來操作 linkedin.com

---

## 0. 結論摘要

1. **核心規則：架構圖、流程圖、資料圖一律由程式產生**（從結構化 spec 產生 D2、Graphviz、Mermaid 原始碼，或直接用 matplotlib、SVG 模板）。**AI 生成圖片只能用在抽象的封面或氛圍圖**，圖上不放技術文字、元件名稱或數據。
2. **MVP 零系統依賴的組合**：Pillow（卡片）加 matplotlib（圖表）加 Jinja2 SVG 模板。本機已實測（3 張卡片 0.058 s）。
3. **圖表引擎首選**：**Graphviz**（`dot`，有 Windows installer，Python 有 `graphviz` 套件；需要使用者同意安裝）或 **D2**（有 user-scope MSI，不需要 admin）。Mermaid 可以當「貼文內 code block 或 GitHub 顯示」用；要產生圖片的話，mermaid-cli 會帶進 puppeteer 和 Chromium。
4. **AI 封面圖**（選配）：每張 $0.005–$0.21，視模型和品質而定（§3）。**每張都要經過 vision 模型檢查，再經過人工審核。**
5. **LinkedIn 尺寸**：link 預覽用 1200×627（1.91:1，LinkedIn Help 官方）；document/PDF 貼文上限 100 MB、300 頁（LinkedIn Help 官方）。純圖片貼文用 1080×1080 或 1080×1350，**這是第三方建議，官方 Help 沒有具體尺寸**（PARTIALLY VERIFIED）。

---

## 1. 程式化圖表工具

| 工具 | Windows 安裝 | 依賴 | 授權 | 輸出 | 適合 | 狀態 |
|---|---|---|---|---|---|---|
| **Graphviz** + Python `graphviz` 0.21（2025-06-15） | 官方 Windows installer；本機**沒有安裝**（`dot` 找不到） | Python 套件只是包裝，需要系統裡有 `dot` | Python 套件 MIT；Graphviz 本體 EPL（UNVERIFIED，憑記憶） | SVG、PNG、PDF | 架構和流程圖，自動排版，穩定 | VERIFIED（PyPI、本機 probe） |
| **D2** | 官方 MSI：`*-windows-amd64-user.msi` 裝到 `%LOCALAPPDATA%\Programs\D2`，**不需要 admin** | 單一 binary | MPL-2.0（UNVERIFIED；GitHub API 這次沒回應） | SVG、PNG（PNG 輸出可能要另外下載瀏覽器元件，UNVERIFIED） | 好看的現代架構圖，語法簡潔 | VERIFIED（安裝方式） |
| **Mermaid** CLI（`@mermaid-js/mermaid-cli` 12.2.0） | 用 `npx`；本機已有 Node v24.22.3 | **peerDependency 是 puppeteer ^25**（headless Chromium） | MIT | SVG、PNG、PDF | GitHub 和 Markdown 原生支援，生態最大 | VERIFIED（npm metadata） |
| Kroki（公共服務 kroki.io） | 不用安裝（HTTP） | 網路 | MIT（程式碼）；公共服務免費，由 Exoscale 贊助，**頁面沒寫用量限制** | 支援約 30 種格式（Mermaid、D2、Graphviz、PlantUML…） | 快速原型 | VERIFIED |
| Kroki 自架 | 需要 Linux 經驗（官方說法），通常用 Docker | — | MIT | — | ❌ 不符合原生 Windows、不用 Docker 的限制 | VERIFIED |
| mermaid.ink | 不用安裝（HTTP） | 網路 | UNVERIFIED | PNG、SVG | 快速原型 | UNVERIFIED（這次沒查） |
| **PlantUML** | 需要 **Java**（本機沒有）；部分圖還需要 Graphviz | JRE | GitHub 顯示 LGPL-3.0（PlantUML 有多種授權版本） | PNG、SVG | UML 序列圖 | VERIFIED（GitHub API、本機 probe） |
| **diagrams**（mingrammer）0.25.1（2025-11-22） | pip；**需要 Graphviz** | Graphviz | MIT | PNG、SVG | 雲端架構圖（有 AWS、GCP 等圖示） | VERIFIED（PyPI、GitHub） |
| **matplotlib** 3.11.2 | pip wheel（本機實測） | 無系統依賴 | matplotlib license（PSF 風格） | PNG、SVG | 數據圖（只用公開或合成資料） | VERIFIED（實測 0.82 s，含第一次建 font cache） |
| **Pillow** 13.0.0 | pip wheel（本機實測） | 無 | MIT-CMU | PNG、JPEG | 標題卡、引言卡、封面排版 | VERIFIED（實測） |
| SVG 模板（Jinja2） | 已經是專案依賴 | 無 | — | SVG（要 PNG 的話要再轉檔） | 品牌一致的卡片、版面 | 設計建議 |
| Playwright（本機 HTML 轉 PNG）1.65.3 | pip 加上 `playwright install chromium`（會下載瀏覽器） | Chromium | Apache-2.0 | PNG、PDF | 用 HTML/CSS 排版複雜的卡片或 PDF carousel | VERIFIED（PyPI）；**只能渲染自己的 HTML** |

**建議順序**：
1. MVP：Pillow、matplotlib、SVG 模板（零系統依賴）
2. 圖表：Graphviz（成熟、Python 整合好）或 D2（好看、user-scope 安裝）。兩個擇一，要先問使用者能不能裝系統軟體
3. PDF carousel（document 貼文）：用 Jinja2 HTML 加 Playwright 轉 PDF，或用 Pillow 產多張圖再合成 PDF（`Pillow.save(..., save_all=True)`）

## 2. 圖文一致性檢查

### 2.1 程式化圖表：從同一份 spec 產生

```text
topic_spec.json  (結構化：components[], edges[], claims[], sources[])
   ├─► 文字草稿 prompt（只能引用 spec 裡的元件和說法）
   ├─► diagram.d2 / diagram.dot（由程式從 components 和 edges 產生，不經過 LLM）
   └─► consistency check（程式比對）：
         - 貼文提到的每個元件名稱 ∈ spec.components
         - 圖裡每個節點 ∈ spec.components，每條邊 ∈ spec.edges
         - 數據圖的數值 == spec.metrics（必須是公開或合成來源，並附上 source id）
```

- 圖表**原始碼**（`.d2`、`.dot`）要和產出的圖片一起版控，審核時看 diff
- 內容屬於 `confidential`（內部架構、主機名、IP）時，**不能**畫成圖（CLAUDE.md 硬規則），spec 驗證要擋下來

### 2.2 AI 生成圖：vision 模型檢查加人工審核

已知的失敗模式：AI 圖片生成**常把技術文字畫成亂碼、畫錯元件，或產生看似合理但不存在的圖示**。這是業界普遍觀察到的現象，這次沒有實測，屬於 UNVERIFIED。所以：

1. Prompt 明確要求「no text, no letters, no logos, abstract」
2. 生成後交給 vision 模型（例如 Claude 或 Gemini）判斷，用固定 schema 回答：`{contains_text: bool, contains_logo_or_brand: bool, depicts_specific_tech_component: bool, matches_brief: bool, issues: [...]}`。任一欄位不符合就丟掉重生，最多重試 2 次
3. 人工審核時，要同時顯示圖片、vision 檢查結果和 prompt
4. 在 metadata 記錄模型、prompt 和生成時間。LinkedIn 有 C2PA 標示機制（見 SECURITY_COMPLIANCE_RESEARCH），AI 圖片不要假裝成照片

## 3. AI 圖片生成：價格與條款（2026-12-06）

| Provider / 模型 | 價格 | 免費層 | 條款重點 | 狀態 |
|---|---|---|---|---|
| OpenAI **GPT-Image-2.5 / 2.6**（Sunburst、Flare） | 依 token 計價：**image output $30 / 1M tokens**；image input $8；text input $5（batch 半價）。單張成本要用官方 calculator 估算，**官方沒有直接列每張價格** | 無 | 已有在用的 OpenAI Services Agreement 說明 output 權利。這次讀到的 Service Terms 頁只說「分享公開圖片時授權 OpenAI 展示」，沒有完整的所有權條文 | VERIFIED（價格）／PARTIALLY（條款） |
| OpenAI GPT-Image-2（舊模型，「historical output costs」表） | 1024×1024：low $0.006、medium $0.053、high $0.211；1536×1024：low $0.005、medium $0.041、high $0.165 | 無 | 同上 | VERIFIED（官方 image generation guide） |
| OpenAI GPT Image 1（舊） | 1024×1024：low $0.011、medium $0.042、high $0.167；1536×1024：$0.016、$0.063、$0.25 | 無 | 同上 | VERIFIED |
| Google **Gemini image**（`gemini-nano-banana-2.1`） | 每張 1K **$0.0336**、2K $0.0504、4K $0.113（batch 半價） | **沒有免費層** | Google API 條款 | VERIFIED（AI Studio pricing） |
| Google `gemini-3.1-flash-image`（Nano Banana 2） | 0.5K $0.045、1K $0.067、2K $0.101、4K $0.151 | 沒有 | — | VERIFIED |
| Google `gemini-3-pro-image`（Nano Banana Pro） | 1K/2K $0.134、4K $0.24 | 沒有列出 | — | VERIFIED |
| Google `gemini-3.1-flash-lite-image` | 1K $0.0336（batch $0.0168） | 沒有列出 | — | VERIFIED |
| Google **Imagen** | 現行 pricing 頁**已經沒有 Imagen**。官方 deprecations 頁的搜尋摘要顯示 `imagen-4.0-generate-001` 在 2026-08-17 關閉；Firebase 文件寫 2026-06-24。替代品是 Gemini image | — | — | PARTIALLY VERIFIED（日期有衝突，但都已經過了） |
| Stability AI | 1 credit = $0.01：Stable Image Ultra $0.08、SD 3.5 Large $0.065、Large Turbo $0.04、Medium $0.035、Flash $0.025、Core $0.03、SDXL 從 $0.009 起 | 新帳號送 25 credits | Community License（自架開放權重時）有營收門檻，UNVERIFIED | VERIFIED（docs.stability.ai/pricing） |
| FLUX（Black Forest Labs 官方 API） | 1 credit = $0.01；官方頁的價格欄位**沒有顯示出來** | UNKNOWN | FLUX.2 [dev] 沒有 hosted API，只能本地跑（非商用授權，UNVERIFIED） | PARTIALLY VERIFIED |
| FLUX via **fal.ai** | FLUX 3 Image（edit）$0.048/張；FLUX.1 [schnell] $0.003/MP；FLUX.1 [dev] $0.025/MP；FLUX 2 $0.012/MP；FLUX 2 Flash $0.005/MP | UNKNOWN | 依 fal 和 BFL 條款 | VERIFIED（fal.ai/pricing） |
| FLUX via Replicate | UNKNOWN（沒查） | — | — | UNKNOWN |
| **Midjourney** | **沒有官方公開 API**。第三方報導（2026-08）說 ToS 禁止自動化存取，市面上的「Midjourney API」都是非官方 wrapper | — | 用 wrapper 會有違反 ToS 和封號風險，**不採用** | PARTIALLY VERIFIED（第三方） |

**每張封面成本估計**（1200×627 左右；要生成接近 1536×1024 的尺寸再裁切）：
- 低成本：Gemini flash-lite-image 或 nano-banana-2.1 1K，約 **$0.034**；FLUX 2 Flash 約 1.5 MP，約 **$0.008**（估計）
- 中等：GPT-Image-2 medium 1536×1024 約 **$0.041**
- 高品質：GPT-Image-2 high 約 **$0.165**；Nano Banana Pro 約 **$0.134**
- 每月 13 篇、每篇最多重生 3 次 → 最多 39 張 → **$0.3–$6.5 / 月**（估計）

**商用條款**：個人品牌貼文算不算「商業用途」，每家的定義都不同。每家的條款都要讀全文並請人審核，這份文件**不構成法律意見**。保守做法：AI 圖只放在自己的貼文，不賣、不拿來當商標。

## 4. LinkedIn 圖片規格

| 項目 | 規格 | 來源 | 狀態 |
|---|---|---|---|
| 含 URL 的貼文（link preview） | **1.91:1（1200×627）**；寬度必須超過 200 px，否則會顯示成左側小縮圖；手機 feed 不會裁切，其他比例會加白邊 | LinkedIn Help a563309 | VERIFIED |
| 圖片格式和大小 | PNG 或 JPEG，**最大 3 MB**（但這句寫在 Page 圖片段落，不確定是否也適用貼文圖） | LinkedIn Help a563309 | PARTIALLY VERIFIED |
| 純圖片或圖文貼文 | 官方只說「圖片會放大以符合 feed」，**沒有給尺寸** | LinkedIn Help a563309 | VERIFIED（官方沒有規定） |
| 1080×1080（1:1）、1080×1350（4:5 直式） | 第三方指南普遍建議；單張最大 5 MB（Ayrshare），多圖每張 10 MB（HeyOrca） | 第三方 | UNVERIFIED |
| **Document（PDF carousel）貼文** | 檔案 **≤ 100 MB、≤ 300 頁**；支援 PPT、PPTX、DOC、DOCX、PDF；多圖層的 PDF 要先 flatten；頁面尺寸不同要統一；動畫不會播放；**發佈後不能更換文件**；觀看者可以下載 PDF | LinkedIn Help a518909（頁面約 3 年前更新） | VERIFIED |
| Document 頁面建議尺寸 | 1080×1080 或 4:5（1080×1350）；10–20 頁 | 第三方 | UNVERIFIED |

**建議預設**：
- 單張技術圖：**1080×1350**（直式，在 feed 裡佔比較大，屬於第三方建議）；圖表只有橫式時用 1200×627
- PDF carousel：1080×1350，8–12 頁，每頁字級 ≥ 32 px（設計建議）
- 輸出 PNG ≤ 3 MB（保守採用官方 Page 段落的上限）

> 發佈方式只能用官方 API 或手動（見 LINKEDIN_API_FEASIBILITY），本工具只負責產生檔案。

## 5. 個人品牌視覺風格提案

### 5.1 字型（全部是 OFL-1.1，可以和 repo 一起散佈；授權由 GitHub API 確認）

| 用途 | 字型 | 授權 | 狀態 |
|---|---|---|---|
| 標題、內文 | **Inter**（rsms/inter） | OFL-1.1 | VERIFIED |
| 替代內文、IBM 風格 | **IBM Plex Sans**（IBM/plex） | OFL-1.1 | VERIFIED |
| 程式碼、指令 | **JetBrains Mono**（JetBrains/JetBrainsMono） | OFL-1.1 | VERIFIED |

TTF 檔放在 `assets/fonts/`，附上 `OFL.txt`。Windows 系統字型（Segoe UI、Consolas）只能在本機測試，不能散佈。

### 5.2 色盤（Dark 為主，另提供 light 版；對比度要用 WCAG 工具驗證，這次沒驗）

| 角色 | Dark | Light |
|---|---|---|
| 背景 | `#0F172A`（slate-900） | `#F8FAFC` |
| 主文字 | `#F8FAFC` | `#0F172A` |
| 次要文字 | `#94A3B8` | `#475569` |
| 主強調色（品牌） | `#22D3EE`（cyan，對應「資料、DB」意象） | `#0E7490` |
| 次強調色 | `#A3E635`（lime，用在「OK、成功」標記） | `#4D7C0F` |
| 警示 | `#F59E0B` | `#B45309` |
| 圖表類別色 | 最多 4 色，由強調色衍生，並做色盲友善檢查 | 同 |

刻意**不用 MongoDB 或任何公司的品牌綠或 logo**，避免讓人誤以為是官方內容（見 SECURITY_COMPLIANCE_RESEARCH 的冒用風險）。

### 5.3 版面模板（Pillow 或 SVG）

1. **Title card**：左側 16 px 強調色直條、大標（Inter Bold 64–72 px）、副標（JetBrains Mono 28–32 px），右下角放小字的個人 handle（只放 handle，不放公司名）
2. **Diagram card**：上方是標題列，中間是程式化圖表（SVG 置中、留白 ≥ 64 px），下方是「Source: spec id / docs link」
3. **Code/command card**：深色程式碼區塊，限制在 12 行以內，語法高亮（可以用 Pygments，UNVERIFIED 依賴數），只放合成的範例
4. **Chart card**：matplotlib 加自訂 rcParams（字型、色盤），標題寫結論，不寫「Figure 1」
5. **Carousel page**：頁碼放右上角；第 1 頁是 hook，最後一頁是摘要加 CTA（不能誘導互動，LinkedIn 社群政策）

---

## 6. 未解決

- Graphviz 和 D2 的確切授權條文：UNVERIFIED，要讀上游的 LICENSE 檔
- GPT-Image-2.5、2.6 實際每張的 token 數和成本：UNKNOWN，要用官方 calculator 或實測
- BFL 官方 FLUX 單價：UNKNOWN（頁面沒顯示出來）
- LinkedIn 純圖片貼文的官方建議尺寸：官方沒有給
- 每家 AI 圖片條款裡「商用」的定義和 output 所有權全文：要人工逐家審閱
