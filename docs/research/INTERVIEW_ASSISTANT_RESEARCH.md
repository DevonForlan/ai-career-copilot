# 面試助理研究（Interview Assistant Research）

- 研究日期：2026-12-06
- 狀態標記：VERIFIED、PARTIALLY VERIFIED、UNVERIFIED、UNKNOWN。價格一律附檢查日期（2026-12-06）。
- 相關文件：[`OPEN_SOURCE_EVALUATION.md`](OPEN_SOURCE_EVALUATION.md) §10（Voice）、[`RESUME_GENERATION_RESEARCH.md`](RESUME_GENERATION_RESEARCH.md)（verified achievements 模型）

## TL;DR

1. 面試助理是 **事前練習工具**：依 JD 產生題庫、STAR 故事、模擬面試、評分回饋、英文詞彙清單。
2. **明確排除「即時隱藏式面試作弊 copilot」**，包括面試進行中聽音、即時提示答案、在螢幕分享時隱藏的工具（理由見 §6）。
3. STAR 故事 **只能綁定 verified achievements**，沿用 resume 的 truthfulness 機制。
4. MVP 只做文字模式。語音模式（faster-whisper 本機 STT 加可選 TTS）放到 Phase 2；Windows 上用 CPU int8 即可。
5. 成熟、可直接採用的 OSS 面試工具：**沒有找到**（GitHub 搜尋結果多為星數個位數的學生專案）。可參考的設計來自 Resume Matcher 的 interview prep、ai-job-search 的 `/interview` 指令、career-ops。功能本身應自行實作（REBUILD）。

---

## 1. 功能設計

### 1.1 依 JD 產生題庫

- 輸入：結構化的 JD（`must_have`、`nice_to_have`、seniority、domain，JD 視為 untrusted data）、公司研究筆記（使用者提供、附 URL）、使用者的 verified achievements。
- 題型分類：
  - `behavioral`：衝突、失敗、影響力、跨團隊合作、ownership
  - `technical_depth`：例如 MongoDB replica set 選舉、sharding key 設計、index 選擇、CDC/Kafka exactly-once、資料管線回填
  - `system_design`：資料平台、即時管線、多區域資料庫
  - `role_fit` / `motivation`：為什麼換工作、為什麼海外、為什麼這家公司
  - `logistics`：簽證、搬遷、到職時間、薪資期待。答案只能來自 profile 的明確欄位，不得推論。
- 每題附上：考察點、對應 JD 的哪一條要求、建議引用的 `achievement_id`（可能為空，代表「這是經驗缺口，需要誠實回答或補學習」）。
- 資料表：`interview_questions(id, job_id, kind, question, rationale, jd_requirement, suggested_achievement_ids_json, source)`。`source` 可為 `generated`、`user`、`glassdoor_note_manual`（使用者自己抄寫的面經，不爬取）。

### 1.2 STAR 故事庫（綁定 verified experiences）

```sql
CREATE TABLE star_stories (
  id INTEGER PRIMARY KEY,
  achievement_id INTEGER NOT NULL REFERENCES achievements(id),
  title TEXT, situation TEXT, task TEXT, action TEXT, result TEXT,
  themes_json TEXT,              -- ["ownership","conflict","performance-tuning"]
  confidential_scrubbed INTEGER NOT NULL DEFAULT 0,  -- 已去除客戶名、內部系統名
  word_count INTEGER, approved_at TEXT
);
```

- `result` 中的數字必須存在於 achievement 的 metric 欄位（沿用 resume 的 numbers_check）。
- 去除機密資訊：客戶名、內部 hostname 一律以泛稱取代（例如「a top-3 Taiwanese bank」需使用者確認可以公開這樣描述）。
- 一個故事對應多個主題；題庫產生時依主題比對，挑出最適合的故事。

### 1.3 模擬面試

- **文字模式（MVP）**：LLM 扮演面試官，依題庫出題並追問（最多 2 層 follow-up），session 存在 `mock_sessions` 與 `mock_turns` 表。採 plain Python state machine：`asking → awaiting_answer → evaluating → follow_up | next_question → summary`。
- **語音模式（Phase 2）**：
  - STT：**faster-whisper**（MIT，v1.2.1）。README 的 benchmark（VERIFIED）：small model 在 CPU int8 上轉錄 13 分鐘音訊約 1 分 42 秒、記憶體 1,477MB；GPU 需 CUDA 12 + cuDNN 9。英文面試練習用 `small.en` 或 `medium.en` 即可。模型首次需要從 Hugging Face 下載（**未本機測試**）。
  - 錄音：瀏覽器 `MediaRecorder` 錄成 webm → POST 到本機 FastAPI → faster-whisper。不需要額外的 JS 框架，幾十行原生 JS 即可。
  - TTS（讓面試官「說話」，可選）：
    - Piper（`OHF-Voice/piper1-gpl`，GPL-3.0；舊 `rhasspy/piper` 已 archived）→ 以獨立程序呼叫。
    - 瀏覽器內建的 Web Speech API `speechSynthesis`：零安裝、Windows 內建語音，**最簡單，建議作為首選**（未測試）。
    - edge-tts REJECT（非官方端點）。Kokoro 不支援 Python 3.13（PyPI `<3.13`，VERIFIED）。
  - 語音分析指標（可在本機計算）：語速（WPM）、填充詞（um、uh、like、you know）次數、單次回答長度（行為題的目標約 1.5 到 2.5 分鐘，屬經驗法則，**UNVERIFIED**）、停頓。

### 1.4 回答評分 rubric

LLM-as-judge 加 deterministic 指標，結果存在 `mock_turns.scores_json`：

| 維度 | 1 分 | 3 分 | 5 分 |
|---|---|---|---|
| 結構（STAR 完整度） | 沒有結構 | 有 S/T/A，R 模糊 | 四部分清楚，A 佔大部分篇幅 |
| 具體性 | 泛泛而談，「我們」為主 | 有具體技術細節 | 具體技術、決策理由、取捨 |
| 個人貢獻 | 看不出個人角色 | 部分 | 明確「I did / I decided」 |
| 成果與量化 | 沒有成果 | 有定性成果 | 有 verified 數字或明確影響 |
| 與題目或 JD 的相關性 | 離題 | 部分相關 | 直接回應考察點 |
| 英文表達（非母語） | 影響理解 | 可理解，有文法錯誤 | 流暢、用詞精確 |
| **Truthfulness**（硬性） | 出現 verified 紀錄中沒有的事實 → 標紅並列出 | — | 所有事實都可追溯 |

- 回饋輸出：1 條最重要的改進建議、改寫示範（只使用 verified 事實）、該題的 follow-up 練習題。
- 偏差控制：同一回答評兩次取平均，或要求先列證據再給分；rubric 版本化（`rubric_version`）。

### 1.5 英文詞彙與表達清單

- 來源：使用者的模擬回答（找出重複用詞、中式英文）、JD 用語、技術領域的慣用說法（例如 "we sharded on a hashed key to avoid hot spots"）。
- 資料表：`vocab_items(term, meaning_zh, example_en, source_kind, source_id, next_review_at, ease)`，採簡易 SM-2 間隔重複。可與 LinkedIn 貼文寫作共用。

### 1.6 公司特定題目

- 只用合規來源：使用者提供的公司研究筆記、公司官方 engineering blog 或 careers page（trafilatura 抽取，untrusted）、使用者手動記錄的面經。
- **不爬取 Glassdoor 或 LeetCode Discuss**（ToS），也不使用外洩的題庫。
- 產生「反問面試官」的問題清單（團隊、on-call、資料規模、成功指標），附上來源 URL。

---

## 2. 商業產品回顧（只參考設計，不整合）

| 產品 | 定位 | 有價值的設計 | 疑慮 | 狀態 |
|---|---|---|---|---|
| **Final Round AI** | 模擬面試 + 「Interview Copilot」（即時協助） | 模擬面試的部分評價不錯（第三方評論） | G2 的列表描述 Copilot 有「Stealth Mode… runs quietly in the background during interviews—even while screen sharing—without the interviewer noticing」，屬於 §6 排除的類型。價格說法不一（$25 到 $150/月，依方案與計費週期而異），官網未清楚公布 | PARTIALLY VERIFIED（第三方來源，2026-12-06） |
| **Yoodli** | AI 口說教練、roleplay 模擬面試 | 語速、填充詞、非語言回饋；明確**不是**即時 copilot | 價格資料來自競爭對手 Final Round AI 的部落格：Free 5 次 roleplay、Pro 約 $8/月（年繳）、Advanced 約 $20/月（年繳） | UNVERIFIED（價格） |
| **Google Interview Warmup** | 免費的 Google 練習工具（轉錄 + 關鍵詞分析） | 「回答中提到的 job-related terms」視覺化很有啟發 | 多個第三方來源稱已在 2026 年停止服務、網址導向一般文章，但找不到 Google 官方公告 | PARTIALLY VERIFIED（停用） |
| **Pramp / Exponent** | 同儕真人模擬面試；Exponent 收購 Pramp 的資產（官方 blog 與 PR Newswire） | 真人練習無法取代 → 建議使用者把本工具當作真人練習前的準備 | 品牌與價格資訊不一致 | PARTIALLY VERIFIED |

---

## 3. OSS 專案回顧

| 專案 | 內容 | 結論 |
|---|---|---|
| Resume Matcher `services/interview_prep.py` | 「structured, resume-grounded interview prep for saved tailored resumes」（README VERIFIED），4,470 bytes | REFERENCE：「以 tailored resume 為根據」與我們的設計一致 |
| ai-job-search `/interview` | 每一輪面試的準備流程（README VERIFIED） | REFERENCE |
| career-ops | 公司深度研究模式、談判腳本（README VERIFIED） | REFERENCE（談判腳本屬 Phase 3） |
| GitHub 搜尋「mock interview ai」 | 前幾名星數 17、8、5，都是學生作品（`gh search repos`，2026-12-06） | 沒有可用的成熟專案 |
| `yangshun/tech-interview-handbook`（MIT）、`jwasham/coding-interview-university`（CC-BY-SA-4.0） | 準備內容與題庫參考 | REFERENCE（內容，不是軟體；CC-BY-SA 內容若要納入需遵守 share-alike） |
| faster-whisper | 本機 STT | INTEGRATE（Phase 2） |

---

## 4. 架構建議

```
JD（untrusted） ─┐
公司筆記（user） ─┼─> question_generator ──> interview_questions
verified achievements ─┘                         │
                                                 v
star_stories (achievement_id NOT NULL) ──> mock_session state machine
                                                 │  （文字；Phase 2：MediaRecorder → faster-whisper）
                                                 v
                                   evaluator（rubric + truthfulness check）
                                                 │
                                                 v
                          feedback、vocab_items、learning gaps → Learning Intelligence
```

- 所有 LLM 呼叫都經過 `providers/llm`，並有 mock 實作；`confidential` 紀錄不送外部 LLM。
- 經驗缺口（例如 JD 要求 Databricks，但沒有 verified 紀錄）→ 產生 `skill_gaps` 給 Learning Intelligence 模組，而不是捏造答案。

---

## 5. 實作階段

| Phase | 內容 |
|---|---|
| MVP | 題庫產生、STAR 故事 CRUD 與綁定、文字模擬面試、rubric 評分、truthfulness 檢查 |
| Phase 2 | 錄音 → faster-whisper 轉錄、語速與填充詞指標、瀏覽器 TTS |
| Phase 3 | 詞彙間隔重複、公司特定反問清單、談判練習 |

---

## 6. 明確排除：即時隱藏式面試 copilot（倫理與 ToS 說明）

**不實作、不整合、不提供任何以下功能**：
- 在真實面試進行中擷取對方語音或畫面，並即時產生答案或提示。
- 任何「stealth」、「undetectable」、在螢幕分享時隱藏、或繞過面試平台監測的模式。
- 線上評測或 coding test 進行中的 AI 代答。

理由：
1. **誠信與欺騙**：面試是在評估候選人本人的能力；隱藏式即時代答是對雇主的實質欺騙，與本專案的 truthfulness 原則（只呈現真實、可驗證的經驗）直接衝突。
2. **ToS 與法律風險**：多數線上評測平台與雇主的面試規範禁止未經揭露的外部協助（各平台條款未逐一驗證，**PARTIALLY VERIFIED**）。在未告知的情況下錄下面試對話，在部分司法管轄區可能違反雙方同意錄音的法規（因地區而異，**UNVERIFIED**，非法律意見）。
3. **職涯風險**：被發現會導致 offer 撤回或解僱，對海外求職的個人品牌傷害極大。即使沒被發現，進入一個靠作弊取得、自己無法勝任的職位，風險也很高。
4. **資料安全**：即時擷取面試對話會把第三方（面試官）的個人資料送到外部 LLM，牽涉個資法規。

允許的做法：面試**前**的練習與準備；面試**後**由使用者自行回憶記錄，做 retrospective 分析；在面試中看自己事先準備、雇主允許的筆記（依雇主規範，由使用者自行判斷）。
