# UI Design

## 1. 技術與語言

- FastAPI + Jinja2 server-rendered + HTMX（局部更新）+ 單一 CSS 檔。無 SPA、無 build pipeline。
- **介面語言：繁體中文**；產出內容（LinkedIn 文章、履歷、求職信、面試答案）：**英文**，可切換顯示中文對照。
- 完整中英雙語介面評估：需要把所有模板字串抽成字典（Jinja2 + 簡單 `t()` 函式），約 1–2 天工作量，但單人使用收益低 → **MVP 不做**，模板中字串集中定義以保留未來可能性（DECISION_LOG D-011）。

## 2. 資訊架構（21 個建議頁面 → 整併為 10 個導覽項目）

| 導覽 | 包含的頁面（原需求） | MVP? |
|---|---|---|
| 總覽 Dashboard | Overview Dashboard | ✅ |
| 內容 Content | Content Studio、Topic Management、Research Library、Draft Review、Publishing Calendar | ✅（Calendar 為列表檢視） |
| 成效 Analytics | LinkedIn Analytics、Career Analytics | 部分（手動輸入 + 基本表格） |
| 職缺 Jobs | Job Discovery、Job Matching、Company Intelligence | ✅（Company 為 P1） |
| 應徵 Applications | Application Studio、Resume Management、Application Tracker | ✅ Tracker + Resume |
| 人脈 Network | Networking、InMail Management | P1 |
| 面試 Interview | Interview Studio | P2 |
| 學習 Learning | Learning Intelligence | P2 |
| 知識庫 Knowledge | Personal Knowledge Base | ✅ |
| 設定 Settings | Settings、Premium Intelligence（方案設定） | ✅ |

## 3. 關鍵頁面規格

### Dashboard
- 輸入：無。輸出：今日新職缺（分數 ≥ 門檻）、待審文章、待核准、需對帳的 outbox、即將到期的 token、近期應徵狀態變化、排程作業健康度。
- 自動化程度：純讀取。

### Content › Draft Review（最重要的人工 gate）
```
┌ Topic / Pillar / Type ───────────────────────────── state: in_review ┐
│ [Draft (EN)]                         │ Review panel                    │
│  editable textarea, char count 0/3000│  ✔ citations resolved           │
│  [中文對照] toggle                    │  ✖ 2 uncited numeric sentences  │
│                                      │  ✔ confidentiality clean        │
│ [Brief] claims C1..Cn + quotes + URL │  ✔ originality 4% (max run 6)   │
│ [Visual] SVG preview + consistency   │  ✖ "I deployed…" needs KB link  │
│                                      │ [Request changes] [Approve]     │
└──────────────────────────────────────┴─────────────────────────────────┘
```
- 「Approve」按鈕在 review 有任何 ✖ 時停用（可由使用者勾選「我已確認並承擔」覆寫，覆寫會記錄在 `workflow_event`）。
- 核准後編輯 → 自動退回 drafting（顯示提示）。

### Jobs › Job Detail
- 左：JD 原文（高亮被抽取的句子，點擊跳到對應事實）。右：分數、各維度條、符合/缺少/未知、簽證狀態徽章（四態，附原文）、履歷建議、「不得宣稱」清單。
- 動作：Shortlist / Ignore / Create application。

### Knowledge Base
- 表格 + 篩選（kind / verification / confidentiality）。編輯表單強制選擇 confidentiality；選 `confidential` 時 allowed_* 自動停用（與 DB CHECK 一致）。
- 匯入：LinkedIn 官方匯出 zip、JSON Resume。

### Settings
- 求職偏好（B2 全部欄位）、Provider 選擇（含每個 provider 的資料等級上限說明）、LinkedIn 授權狀態與到期日、**訂閱方案（未確認時顯示「未設定」，不預設 Premium Career）**、發布模式（click / schedule + 風險說明）。

## 4. 狀態管理與錯誤處理

- 所有狀態在 SQLite；頁面重新整理不遺失。長作業（LLM 生成）以 HTMX polling 顯示進度，作業本身寫入 `workflow_event`。
- 錯誤以頁內提示顯示（含可重試按鈕）；`EgressBlocked` 顯示被偵測的類型（不顯示機密內容本身）。
- 權限控制：單一使用者、只綁 localhost；不做登入系統（DECISION_LOG D-012）。若未來部署到 VPS，需加上身分驗證後才可上線。
