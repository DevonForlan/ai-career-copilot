# OSS 本機安裝 PoC（Install Probe）

- 日期：2026-12-06
- 機器：Windows 11 Pro 10.0.26300；主控台 code page 為 cp950（繁中）；Python 3.13.17（使用者層級安裝）
- 位置：拋棄式 venv，建在 session scratchpad（`...\scratchpad\oss\venv`），**沒有安裝任何東西到 repo**。venv 大小約 244 MB（含 rendercv[full] 的全部依賴）。
- 性質：這是**真實本機安裝與執行**，不是 mock。所有資料都是 synthetic（「Test Person」與 RenderCV 內建範例），沒有使用真實履歷。

## 指令

```bash
python -m venv venv
venv/Scripts/python.exe -m pip install --upgrade pip
venv/Scripts/python.exe -m pip install "rendercv[full]"     # 17:35:06 → 17:35:41 ≈ 35 s
venv/Scripts/python.exe -m pip install python-docx           # 已被 rendercv 依賴帶入或另外安裝
venv/Scripts/python.exe -m pip install trafilatura           # 合計至 17:35:59
venv/Scripts/rendercv.exe new "Test Person"
venv/Scripts/rendercv.exe render Test_Person_CV.yaml
venv/Scripts/python.exe -m pip install pypdf                 # 只為了驗證 PDF 抽字
```

## 安裝後版本（`pip list` 擷取）

| 套件 | 版本 |
|---|---|
| rendercv | 2.8 |
| typst（PyPI，內含編譯器） | 0.15.2 |
| rendercv-fonts | 0.5.1 |
| python-docx | 1.2.0 |
| trafilatura | 2.4.0 |
| lxml | 6.2.1 |
| pydantic | 2.14.4 |
| Jinja2 | 3.1.6 |
| rich | 15.0.0 |
| typer | 0.29.3 |
| pypdf | 7.2.0 |

## 結果

### 1. RenderCV + Typst：成功（但有 Windows 主控台問題）

- 第一次執行（預設環境）：`rendercv new` 與 `rendercv render` 都在結尾丟出
  `UnicodeEncodeError: 'cp950' codec can't encode character '✓'`（rich 在 Windows console 印 ✓）。**檔案仍正確產生**，exit code 為 0，但 traceback 會讓排程 log 看起來像失敗。
- 第二次執行（`PYTHONUTF8=1`、`PYTHONIOENCODING=utf-8`）：輸出乾淨。`new` 約 1.5 秒，`render` 約 2.0 秒（wall clock，含 Python 啟動）。
- 產出物：`Test_Person_CV.pdf`（74,864 bytes，2 頁）、`.typ`（10,417）、`.md`（5,634）、`.html`（10,660）、`_1.png`、`_2.png`。
- **不需要**另外安裝 Typst CLI、LaTeX、GTK、Chromium。
- PDF 抽字（pypdf 7.2.0）：
  - 文字層完整，heading（Education、Experience 等）與 bullet 都可讀。
  - 聯絡列抽出 **5 個 Private Use Area 字元**（icon 字型），對 ATS 來說是雜訊 → 在 `design` 中關閉 icon（產生的 YAML 有 `show_icons` 選項）。
  - 地點與日期放在右欄，抽字時排在 bullets 之後。多數 ATS 能接受，但若要最保險，可選用把日期放在同一行的 theme，或自訂 Typst template。
  - 用 `python -I` 時 `PYTHONUTF8` 會被忽略，直接 print 非 cp950 字元會再次崩潰，所以應寫檔而不是 print。

### 2. python-docx：成功

- synthetic 腳本：標題、聯絡列、Experience heading、`List Bullet` 樣式兩點、Skills。產生耗時 0.121 秒，檔案 36,807 bytes。
- 沒有任何 Windows 問題。

### 3. DOCX → PDF via Word COM（沒有安裝套件，使用已裝的 Microsoft Office）

- PowerShell `New-Object -ComObject Word.Application` → `Documents.Open` → `SaveAs(..., 17)`（wdFormatPDF）。
- 成功，耗時約 7.6 秒（含 Word 冷啟動），PDF 189,635 bytes（內嵌字型）。
- pypdf 抽字結果與原文完全一致、順序正確（單欄，無表格）。
- 限制：需要安裝 Word 授權；COM 在 Task Scheduler「不論使用者是否登入都執行」模式下常見失敗（Office 不支援 server-side automation，**UNVERIFIED，本次未測**），應只在互動式工作階段使用。

### 4. trafilatura：成功

- `fetch_url('https://peps.python.org/pep-0008/')` 耗時 0.62 秒，`extract(output_format='markdown', with_metadata=True)` 耗時 0.12 秒，輸出 44,349 字元。title 與 date（2025-04-04）都有正確抽出。
- 警告：urllib3 `DependencyWarning`（缺 PySocks，無害）。主控台用 cp950 印出 en-dash 會亂碼，寫檔正常。

## 未測試（刻意）

- presidio-analyzer：需下載 spaCy 大型模型（數百 MB），超出「最多 3 個函式庫」的範圍。留待實作時用小模型（en_core_web_sm）驗證。
- WeasyPrint：官方 Windows 文件要求 MSYS2 + Pango，已判定為 REJECT，所以沒有安裝。
- D2、Graphviz、faster-whisper：屬外部 binary 或可選功能，之後再驗證。

## 對專案的行動項

1. 所有 CLI 入口（`.bat`、Task Scheduler）設定 `PYTHONUTF8=1`；`main()` 開頭呼叫 `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`。
2. RenderCV 包在 `render_resume_pdf(yaml_path) -> pdf_path` 函式後面，用 subprocess 呼叫並判斷 exit code 與檔案是否存在，不要解析 rich 的輸出。
3. 每次產生 PDF 後執行一次 pypdf round-trip 檢查（heading 是否存在、PUA 字元數為 0、email 與電話可被抽出）。
