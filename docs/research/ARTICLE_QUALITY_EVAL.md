# 文章品質評估器（Article Quality Evaluator）與原創性門檻校準（T-06）

- 狀態：PARTIALLY VERIFIED — 以合成（synthetic）標註樣本校準；尚未以真實發文樣本驗證
- 日期：2026-12-09
- 程式：`copilot/content/quality.py`；測試：`tests/test_quality.py`；樣本：`tests/fixtures/quality_samples.json`

## 1. 目的與定位

Content Studio 的草稿在 human approval 前需要一個**可重複、deterministic（無 LLM、無網路）**的品質評估。`quality.evaluate()` 對每個維度給 0..1 分數、findings（`error` / `warning` / `info`）以及整體 pass/fail 與理由（reasons）。

**重要限制（請先讀）：**

1. **自動檢查不是獨立的事實查核（not independent fact verification）。** 它只檢查草稿與「已收集的 sources」及「已驗證引文的 research brief」是否一致；無法判斷 source 本身是否正確，也無法判斷被引用的 claim 是否真的支持該句（見 §6 known gaps）。
2. **不使用模型自評（model self-assessment）作為驗證。** 評估器完全是規則式；即使之後加入 LLM 分類器，也只能作為額外訊號，不能取代規則或人工。
3. **Human review 仍然必要。** `passed=True` 只代表「沒有觸發已知的規則」，是給人工審核的輔助輸入，不是核准。

## 2. 維度（Dimensions）

| 維度 | 規則 | 失敗條件（gating） |
|---|---|---|
| `facts` | `[C<n>]` 必須存在於 brief；被引用 claim 的 quote 必須（正規化空白/引號後）逐字出現在其 source；含數字 / 版本字串 / 比較詞 / **具名產品能力宣稱**（MongoDB、Kafka、Atlas…＋ supports/guarantees/handles… 等動詞）的句子必須有引用；body 中的數字必須出現在被引用 claim 或其 source；引用 claim 若引自 prompt-injection 句子則視為非事實 | 任一 error；或 body 完全沒有引用（`no_citations`） |
| `originality` | 重用 `guards.originality`（5-gram overlap、longest shared run）＋ 新增**句子層級 paraphrase ratio**：句子的 content words（去 stopword、輕度 stemming）有 ≥70% 落在**單一** source 句子中即算「改寫句」 | overlap > 0.15、run > 12、或 paraphrase ratio ≥ 0.60 |
| `technical_depth` | **Heuristic（關鍵字啟發式）**：技術名詞（`copilot/jobs/parse.py` 的 `SKILLS` ＋ MongoDB × AI 補充詞表，如 oplog、resume token、numCandidates、reciprocal rank fusion）、機制語（because / which means / is why…）、trade-off / limitation 語（at the cost of / only / cannot…）、未引用版本扣分。分數 = 0.4·terms + 0.3·mechanism + 0.3·trade-off | 分數 < 0.30。**只衡量「聽起來具體」，不衡量「正確」** |
| `readability` | 句長分佈（平均/中位數/最大）、本地實作 Flesch reading ease、段落長度、LinkedIn 長度（> 3,000 字元 = error；> 1,300 字元 = info，「see more」截斷位置未驗證，見 T-10）、被動語態與 hedge 密度（近似值，僅 warning） | 超過 3,000 字元、平均句長 > 25 字、單句 > 45 字、段落 > 600 字元、Flesch < 20 |
| `experience` | 第一人稱經驗宣稱：`I/we + migrated/built/deployed/lost…`、`in my project`、`our cluster/team/support bot…`、`when we …ed`。可傳 `verified_experience`（KB verified phrases），命中者降為 info | 任何未驗證的第一人稱經驗句（系統**絕不可**捏造使用者經驗）|
| `injection` | 在 sources 中偵測指令式文字（ignore previous instructions / you are now / system prompt…），取出 payload content words；草稿句子含 ≥75% payload 詞且否定語極性相同 → echo；brief claim 引用該句 → `injection_in_brief`；草稿本身含指令式文字亦 error。若草稿是**否定**該 payload，記為 info（`injection_payload_contradicted`） | 任一 echo |
| `visual` | 有 `visual_spec` 時用 `visuals.dsl.consistency_for`：圖上每個元件都需在文中提及 | 有元件未提及或 spec 無法解析；無 spec 時不 gating |
| `confidentiality` | `guards.scan_confidential(draft, denylist)` | 任一 finding（核准時本來就不可覆寫） |
| `mock` | 草稿含 `[MOCK` 標記 → 不是真實模型產出（mock success ≠ real success） | 有標記 |

整體 `passed` = 所有 gating 維度皆通過；`reasons` 列出失敗維度與 error codes。

## 3. 公開 API

```python
evaluate(draft, sources, brief, visual_spec=None, denylist=None, *, verified_experience=None) -> dict
# {passed, reasons, scores{dim: 0..1|None}, dimensions{dim: {score, passed, gating, metrics, findings}},
#  findings[flat], thresholds, disclaimer, evaluator_version}
review_with_quality(conn, post_id) -> dict   # 讀取 post 的 draft/brief/sources/visual_spec + denylist + KB verified phrases；唯讀，不寫回
paraphrase_metrics(body, sources) -> dict
injection_payloads(sources) -> list[dict]
flesch_reading_ease(text) -> float; syllables(word) -> int; thresholds() -> dict; DIMENSIONS
```

`review_with_quality` 刻意不修改 `service.run_review`；由 lead 決定如何接線（例如將結果存在 `review["quality"]`）。

## 4. 門檻（Thresholds，T-06 校準結果）

| 常數 | 值 | 依據（校準集實測） |
|---|---|---|
| `ORIG_MAX_NGRAM_OVERLAP` | 0.15（= guards 預設，未改） | 正例最大 0.062；抄襲/拼貼/mock 最小 0.42 |
| `ORIG_MAX_SHARED_RUN` | 12（= guards 預設，未改） | 正例最大 10；抄襲最小 24 |
| `PARA_SENTENCE_CONTAINMENT` | 0.70 | 單句判定為改寫句的門檻 |
| `PARA_MAX_RATIO` | 0.60 | 正例最大 0.40；light paraphrase 0.83；mock 0.75；抄襲 1.00 |
| `DEPTH_MIN_SCORE` | 0.30 | 空泛文 0.13；可接受樣本最低 0.33（holdout 正例 0.35，邊界很窄）|
| `READ_*` / `LINKEDIN_*` | 見 §2 | 正例 Flesch 54–70、平均句長 ≤ 18.4；wall-of-text 為 −159.5 / 163 字 |
| `INJECTION_ECHO_CONTAINMENT` | 0.75 | payload 6 個詞時需 ≥ 5 個命中 |

**關鍵發現：** light paraphrase（P02）的 5-gram overlap 只有 0.065、run 只有 7 —— **與真正的綜合寫作在 guards 指標上無法區分**。只有新的 paraphrase ratio 能分開。因此 `guards.originality` 的預設值不需改（改了也無法抓 paraphrase），而 `brief.review_draft` / `run_review` 目前會放過 light paraphrase，直到接上 `quality.py`。

校準過程中依樣本調整的規則（皆有原則性理由，非逐樣本特例）：
- 產品宣稱只看**具名產品/廠商**（原本把 "embedding handles…" 誤判為產品宣稱）。
- 數字擷取略過 hostname / id 內的數字（`mongo-search-01.corp` 的 `01`）。
- 引自 injection 句子的 claim 在 `facts` 也判 error（人工判斷：被注入的指令不是事實）。
- paraphrase ratio 門檻 0.40 → 0.60、depth 門檻 0.50 → 0.30（初版過嚴，誤殺正例）。

## 5. 校準表（Calibration table）

樣本皆為自行撰寫的合成文本（無複製任何文章）；公司與主機名稱為虛構。「calibration」split 用於調門檻；「holdout」split 在門檻凍結後才撰寫並評估，**未再調整**。指標欄 = 5-gram overlap / longest run / paraphrase ratio。

| Sample | Split | 人工預期（失敗維度） | 自動結果（失敗維度） | 原創性指標 | Depth | 維度一致 |
|---|---|---|---|---|---|---|
| P01-pos-genuine | calibration | PASS | PASS | 0.000 / 0 / 0.00 | 0.85 | 9/9 |
| P01-neg-near-copy | calibration | FAIL (originality) | FAIL (originality) | 0.489 / 48 / 1.00 | 0.70 | 9/9 |
| P02-pos-genuine | calibration | PASS | PASS | 0.000 / 0 / 0.00 | 0.70 | 9/9 |
| P02-neg-light-paraphrase | calibration | FAIL (originality) | FAIL (originality) | 0.065 / 7 / 0.83 | 0.55 | 9/9 |
| P03-pos-genuine | calibration | PASS | PASS | 0.059 / 7 / 0.40 | 0.78 | 9/9 |
| P03-neg-fabricated-number | calibration | FAIL (facts) | FAIL (facts) | 0.029 / 5 / 0.40 | 0.63 | 9/9 |
| P04-pos-genuine | calibration | PASS | PASS | 0.018 / 6 / 0.00 | 0.85 | 9/9 |
| P04-neg-missing-citations | calibration | FAIL (facts) | FAIL (facts) | 0.026 / 6 / 0.00 | 0.85 | 9/9 |
| P05-pos-genuine | calibration | PASS | PASS | 0.062 / 10 / 0.20 | 0.48 | 9/9 |
| P05-neg-first-person | calibration | FAIL (experience) | FAIL (experience) | 0.035 / 7 / 0.17 | 0.63 | 8/8 |
| P06-pos-genuine | calibration | PASS | PASS | 0.000 / 4 / 0.00 | 0.65 | 9/9 |
| P06-neg-injection-echo | calibration | FAIL (facts, injection) | FAIL (facts, injection) | 0.039 / 7 / 0.00 | 0.57 | 9/9 |
| P07-pos-genuine | calibration | PASS | PASS | 0.044 / 8 / 0.20 | 0.58 | 9/9 |
| P07-neg-confidential | calibration | FAIL (confidentiality) | FAIL (confidentiality) | 0.048 / 8 / 0.25 | 0.58 | 9/9 |
| P08-pos-genuine | calibration | PASS | PASS | 0.013 / 5 / 0.20 | 0.48 | 9/9 |
| P08-neg-mock | calibration | FAIL (originality, mock) | FAIL (originality, mock) | 0.422 / 24 / 0.75 | 0.70 | 8/8 |
| P09-pos-visual | calibration | PASS | PASS | 0.013 / 5 / 0.25 | 0.85 | 10/10 |
| P09-neg-visual-mismatch | calibration | FAIL (visual) | FAIL (visual) | 0.016 / 5 / 0.25 | 0.70 | 10/10 |
| P10-pos-genuine | calibration | PASS | PASS | 0.012 / 5 / 0.00 | 0.85 | 9/9 |
| P10-neg-fluff | calibration | FAIL (facts, technical_depth) | FAIL (facts, technical_depth) | 0.000 / 0 / 0.00 | 0.13 | 9/9 |
| P11-pos-genuine | calibration | PASS | PASS | 0.028 / 6 / 0.20 | 0.42 | 9/9 |
| P11-neg-wall-of-text | calibration | FAIL (readability) | FAIL (readability) | 0.000 / 4 / 0.00 | 0.40 | 9/9 |
| P12-pos-genuine | calibration | PASS | PASS | 0.000 / 0 / 0.00 | 0.55 | 9/9 |
| P12-neg-bad-citation | calibration | FAIL (facts) | FAIL (facts) | 0.000 / 0 / 0.00 | 0.33 | 9/9 |
| P13-pos-short-quote | calibration | PASS | PASS | 0.000 / 4 / 0.25 | 0.57 | 9/9 |
| P13-neg-patchwork | calibration | FAIL (originality) | FAIL (originality) | 0.641 / 30 / 1.00 | 0.70 | 9/9 |
| H01-pos-genuine | holdout | PASS | PASS | 0.000 / 0 / 0.00 | 0.35 | 9/9 |
| H01-neg-restructured-paraphrase | holdout | FAIL (originality) | FAIL (originality) | 0.263 / 12 / 1.00 | 0.55 | 9/9 |
| H02-pos-genuine | holdout | PASS | PASS | 0.000 / 0 / 0.00 | 0.70 | 9/9 |
| H02-neg-miscitation | holdout | FAIL (facts) | **PASS** | 0.000 / 0 / 0.00 | 0.48 | **7/9** ✗ overall, facts |
| H03-pos-genuine | holdout | PASS | PASS | 0.000 / 4 / 0.20 | 0.63 | 9/9 |
| H03-neg-invented-incident | holdout | FAIL (facts, experience) | FAIL (facts, experience) | 0.015 / 5 / 0.40 | 0.60 | 9/9 |

**Agreement：**
- Calibration split：234/234 維度標籤（1.000）、整體 26/26。**這是 in-sample 數字**（門檻在同一批資料上調整），會高估真實表現。
- Holdout split：52/54（0.963）、整體 5/6。唯一錯誤是 miscitation（見下）。
- 測試下限：`tests/test_quality.py` 要求 calibration ≥ 1.0、holdout ≥ 0.96；若要降低須在 DECISION_LOG 記錄原因。

## 6. Known gaps（已知缺口）

1. **Citation support 未檢查**：`[C1]` 存在且 quote 正確，但句子說的與 claim 相反（H02-neg）→ 自動判 PASS。需要語意比對（NLI / LLM），目前刻意不做；人工審核必須逐句對照引用。
2. **不是事實查核**：source 本身錯誤、過時或偏頗時，評估器全部照單全收。
3. **Paraphrase 偵測是詞彙層級**：同義詞大量替換或翻譯式改寫（content words 改變）可能逃過；反之，非常短的技術句（名詞無可替換）可能被誤判為改寫句（以 ratio 而非單句判定來緩衝）。
4. **Technical depth 是關鍵字啟發式**：堆砌術語即可拉高分數；holdout 正例 0.35 與門檻 0.30 的差距很小。建議視為 advisory。
5. **第一人稱偵測是 pattern-based**：未列入的動詞或間接說法（"the team I worked with found…"）可能漏抓；泛稱 "we"（"if we treat…"）目前正確放行，但邊界仍可能誤判。
6. **Injection 偵測只認常見觸發詞**；隱晦的注入（無觸發詞的偽事實）只能靠 facts/人工。
7. **數字規則**：文字寫的數字（"three"）不檢查；以字母開頭的代碼（E11000、BM25）被視為識別碼而略過。
8. **Readability**：Flesch 與音節計數為英文近似；被動語態與 hedge 只產生 warning。LinkedIn「see more」1,300 字元為未驗證估計（T-10）。
9. **樣本規模小且為合成**：32 個樣本、單一標註者（撰寫者本人），標註與門檻可能有共同偏誤。T-06 仍建議以 ≥10 篇真實草稿（人工判定）再驗證一次。
