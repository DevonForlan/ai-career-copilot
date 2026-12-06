# Visual Tooling Probe（2026-12-06）

本機的真實 probe。**沒有安裝任何系統軟體**；Pillow 和 matplotlib 只裝在 scratchpad 的臨時 venv 裡（不在專案的 `requirements.txt`）。

環境：Windows 11 Pro 10.0.26300，Python 3.13。

## 1. 執行檔偵測（PowerShell `Get-Command`）

| 工具 | 結果 | 版本 / 路徑 | 用途 |
|---|---|---|---|
| `dot`（Graphviz） | ❌ NOT FOUND | — | Python `graphviz` 套件和 `diagrams`（mingrammer）都需要它 |
| `node` | ✅ FOUND | v24.22.3（`C:\Program Files\nodejs\node.exe`） | mermaid-cli、n8n（npm 版） |
| `npx` | ✅ FOUND | `C:\Program Files\nodejs\npx.ps1` | 執行 `@mermaid-js/mermaid-cli` |
| `java` | ❌ NOT FOUND（`java -version` 執行失敗） | — | PlantUML 需要 |
| `d2` | ❌ NOT FOUND | — | D2 |
| `plantuml` | ❌ NOT FOUND | — | — |
| `ollama` | ❌ NOT FOUND | — | 本地 LLM |
| `docker` | ✅ FOUND | `C:\Program Files\Docker\Docker\resources\bin\docker.exe` | 專案硬規則是**不依賴 Docker**，這裡只記錄有沒有 |

npm registry metadata（`npm view`）：
- `@mermaid-js/mermaid-cli` 最新版 12.2.0（modified 2026-11-02），`peerDependencies: puppeteer ^25.0.0`，**要另外裝 puppeteer，也就是會下載 headless Chromium**
- `n8n` 最新版 2.50.7（modified 2026-12-04），`engines.node >=24.0.0`

## 2. Pillow / matplotlib 渲染測試（臨時 venv）

套件版本：Pillow 13.0.0，matplotlib 3.11.2（pip 抓到的是 Windows wheel，不需要編譯器）。

| 測試 | 結果 |
|---|---|
| Pillow 產生 3 張文字卡：1200×627（link）、1080×1080（square）、1080×1350（portrait），深色背景、標題、等寬字副標 | 3 張合計 **0.058 s**；PNG 檔案 30–34 KB |
| matplotlib（Agg backend）長條圖 1200×627 | **0.82 s**（第一次執行要建 font cache，第二次以後會更快，但沒有量測） |

目視檢查 `card_link.png`：英文標題和程式碼字串清楚，沒有亂碼。

注意：這次測試用的是 Windows 系統字型 Segoe UI 和 Consolas，它們**不能隨專案散佈**。正式的品牌素材應該用 OFL 字型（Inter、IBM Plex、JetBrains Mono），把字型檔放進 repo，並附上 OFL 授權檔。

## 3. 結論

- **馬上能用（不需要裝系統軟體）**：Pillow 卡片、matplotlib 圖表、SVG 模板（Jinja2），可以再用 `resvg` 或瀏覽器轉成 PNG
- **需要裝系統軟體**（需要使用者同意）：Graphviz（Windows installer）、Java（PlantUML 需要）、D2（有 user-scope MSI，不需要 admin）
- **Mermaid**：本機已有 Node，`npx @mermaid-js/mermaid-cli` 可行，但會額外下載 puppeteer 和 Chromium（數百 MB，UNVERIFIED 大小）。替代方案：Kroki 或 mermaid.ink 公共服務（**會把圖表原始碼送到第三方**，`confidential` 架構內容不能用），或自架 Kroki（需要 Linux 或 Docker，不符合限制）
