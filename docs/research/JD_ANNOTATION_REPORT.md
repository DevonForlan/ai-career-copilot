# JD 標註集與規則解析器校準報告（round-4：職缺匹配演算法校準）

- 日期：2026-12-09
- 標註方式：**AI 輔助技術標註（`ai_assisted:claude`）**，由 Claude 依 JD 原文標註，非使用者本人偏好
- 驗證狀態：PARTIALLY VERIFIED（標註未經人工逐筆覆核，見「限制」）
- 產出：`tests/fixtures/jd_annotations.json`、`copilot/matching/evaluate.py`、`tests/test_jd_annotations.py`、`copilot/jobs/parse.py`（rules:v2）

## 1. 方法

### 1.1 抽樣
- 母體：本機 DB 中 9,114 筆開放中的公開職缺（Greenhouse / Lever / Ashby 公開 API），以 rubric-v3 的評分結果分層。
- 分層與配額（seed 20261209，每家公司最多 3 筆，約 70% 為相關職稱，例如 database、data eng、support/solutions、AI/ML eng、SRE，其餘為負例）：

| 分層 | 定義 | dev | test |
|---|---|---|---|
| hf_visa | 硬篩：JD 明言不擔保簽證 | 5 | 3 |
| hf_location | 硬篩：地點不在目標國家 | 8 | 4 |
| hf_title | 硬篩：職稱排除（intern、director、AE…） | 4 | 2 |
| pass_75 | 通過硬篩，分數 ≥ 75（母體僅 3 筆） | 1 | 1 |
| pass_60_75 | 通過硬篩，60–75 分 | 9 | 4 |
| pass_40_60 | 通過硬篩，40–60 分 | 9 | 5 |
| pass_lt40 | 通過硬篩，< 40 分 | 5 | 3 |
| **合計** | 63 筆、36 家公司 | **41** | **22** |

- 切分依 job id 固定：各分層內按 id 排序，每 3 筆取第 2 筆進 test。**所有修正只看 dev**，test 為保留集。

### 1.2 標註
- 標註者：4 個 Claude 子代理平行標註，使用同一份標註準則（摘要如下），標註時看不到解析器輸出，以免被錨定。第一輪後統一了「替代清單」規則：例如「Python, Go, or Java」，清單中每個標準技能名都標為 required；若整份清單屬 nice-to-have，則標為 preferred。
- 欄位：
  - `location_countries`
  - `workplace`：onsite / hybrid / remote / unknown
  - `remote_scope`：home（明列台灣）/ global_or_regional / country / unknown
  - `remote_region_includes_taiwan`
  - `visa`：三態，見下方規則
  - `min_years`：只看必要條件，取最大值
  - `seniority`
  - `required_skills` / `preferred_skills`：只用 `copilot/jobs/parse.py` `SKILLS` 的標準名
- 簽證規則（與 CLAUDE.md 一致，永不推論）：
  - CONFIRMED_AVAILABLE / CONFIRMED_UNAVAILABLE 必須有 JD 明文。
  - 僅寫「must be authorized to work in X」、未提擔保的，標為 NOT_SPECIFIED，原句另存 `evidence.work_authorization`。
- 證據：每個非預設標籤都附 ≤200 字元的 JD 逐字引文，共 518 則，皆以程式驗證為原文子字串。
- 公司簡介、福利、EEO、「What you will learn」中提到的技術不算技能需求。
- 標註分布：
  - visa：NOT_SPECIFIED 53 / CONFIRMED_UNAVAILABLE 6 / CONFIRMED_AVAILABLE 4
  - workplace：remote 28 / unknown 19 / hybrid 14 / onsite 2
  - remote_scope：country 25 / global_or_regional 2 / unknown 1
  - 有明確年資：37 筆
  - 技能：required 250 個、preferred 54 個

### 1.3 Fixture 與離線評估
- fixture 只存：job id、公司、職稱、URL、location、ATS workplace、split、分層、抽樣時分數、標籤、證據引文、備註，以及**短 JD 摘錄**。
  - 摘錄每段 ≤600 字元，涵蓋含證據的行、解析器命中的行、各類區段標題。
  - **不存完整 JD**；檔案大小 248 KB。
- 摘錄讓解析器可離線重跑。驗證結果：在摘錄上與在 DB 全文上的指標**完全一致**（dev/test 兩個 split 的每個欄位都相同）。
- 指標定義：
  - 技能：以 (job, skill) 配對計 micro P/R/F1。any_skills 表示不分 required/preferred。
  - 單值欄位：預設值（NOT_SPECIFIED、None、mid_or_unspecified、unknown）視為負例。TP＝明確值且相同；預測了明確值但錯，計 FP；有明確金標但漏判或判錯，計 FN；判錯時同時計 FP 與 FN。
  - workplace 來自擷取時 `normalize.py` 的 ATS 欄位，不是 `parse.py` 的輸出，列出僅供參考。
  - remote_scope 來自 `engine.remote_scope()`。金標為 unknown 的遠端視同「無資訊」。

```
.venv\Scripts\python -m copilot.matching.evaluate --split dev            # 離線（fixture 摘錄）
.venv\Scripts\python -m copilot.matching.evaluate --source db --split test --errors 15
.venv\Scripts\python -m copilot.matching.evaluate --refresh-excerpts     # 解析器規則改動後重建摘錄
```

## 2. 結果

### 2.1 dev（41 筆，用於修正）：before = rules:v1，after = rules:v2

| 欄位 | P before → after | R before → after | F1 before → after |
|---|---|---|---|
| required_skills | 0.779 → **0.909** | 0.851 → **0.971** | 0.813 → **0.939** |
| preferred_skills | 0.864 → 0.913 | 0.731 → 0.808 | 0.792 → **0.857** |
| any_skills | 0.821 → 0.933 | 0.870 → 0.975 | 0.845 → **0.954** |
| visa（明確狀態） | 0.750 → 0.857 | 0.857 → 0.857 | 0.800 → **0.857** |
| min_years | 0.905 → 1.000 | 0.826 → 1.000 | 0.864 → **1.000** |
| seniority | 1.000 → 1.000 | 0.882 → 0.941 | 0.938 → **0.970** |
| workplace（ATS，未改） | 0.778 | 0.778 | 0.778 |
| remote_scope（未改） | 0.762 | 0.941 | 0.842 |

### 2.2 test（22 筆，保留集，未用於調整）

| 欄位 | F1 before（參考） | P after | R after | **F1 after** |
|---|---|---|---|---|
| required_skills | 0.763 | 0.726 | 0.908 | **0.807** |
| preferred_skills | 0.605 | 0.929 | 0.464 | **0.619** |
| any_skills | 0.880 | 0.899 | 0.942 | **0.920** |
| visa | 0.571 | 0.667 | 0.667 | **0.667** |
| min_years | 0.815 | 0.917 | 0.786 | **0.846** |
| seniority | 0.857 | 1.000 | 0.833 | **0.909** |
| workplace（ATS） | 0.774 | 0.857 | 0.706 | 0.774 |
| remote_scope | 0.842 | 0.889 | 0.800 | 0.842 |

test 各欄位都沒有退步，但 required 的 precision（0.726）明顯低於 dev（0.909）。主因是 test 中有幾份 JD 的 preferred 區段沒被辨識（見 3.2），所以 dev 的數字不能當成泛化表現。

### 2.3 真實 DB 重新評分（`jobs score`，9,114 筆開放職缺）

| | rubric-v3 + rules:v1（前） | rubric-v3 + rules:v2（後） |
|---|---|---|
| 通過硬篩 | 2,149 | 2,151 |
| 通過硬篩且 ≥ 60 | 464 | 445 |
| 通過硬篩且 ≥ 75 | 3 | 9 |
| 簽證硬篩 | 34 | 32 |

- 簽證硬篩減少 2 筆，原因是 export-license 句不再被誤判為不擔保。
- ≥60 減少 19 筆，主要因為公司簡介中的雲端與資料庫名詞、泛用「customers」不再被算成需求技能。
- ≥75 的 9 筆為 Supabase Remote Global 與 Neon「Asia」遠端職缺。

## 3. 錯誤分析

### 3.1 dev 上 v1 的主要錯誤（已修正）

| 錯誤 | 次數 | 例子（JD 原文） |
|---|---|---|
| FP Customer-facing：`customers?` / `clients?` 命中公司簡介 | 8 | Cloudflare："…for customers ranging from individual bloggers to SMBs…" |
| FP 雲端、Kafka、K8s、Atlas、RAG 等：命中「About MongoDB」「What you will learn」區段 | 每項 2 | MongoDB："…available across AWS, Google Cloud, and Azure" |
| FN Technical Writing：只認 `documentation` | 7 | ClickHouse："Contribute reference architectures, benchmark harnesses, migration guides" |
| FN Go：只認 `go` 後接 or/and/逗號 | 5 | Coinbase："in a backend language like Python or Go" |
| FN Replica Sets / HA：缺 `replication`、`highly available` | 4 | MongoDB："scalable and highly available distributed systems" |
| FN 日文 JD 的技能與年資：`\w` 邊界把 CJK 字元當成單字字元 | 4 | New Relic："AWS、Azure、Google Cloudなど"、"3年以上の経験" |
| FP visa CONFIRMED_UNAVAILABLE：export-control 句 | 1 | Cloudflare："…export laws without sponsorship for an export license." |
| min_years 錯：取到 "Ideally, 12+ years"；`and/or` 讓字數超過 4 個；preferred 區段的年資被當成必要 | 3 | MongoDB："Ideally, 12+ years…, minimum 7 years of pre-sales experience" |
| FN seniority：Intern 未判為 junior | 1 | Coinbase："Forward Deployed Engineer Intern" |
| FN LLM：`LLM-as-a-Judge`、`LLM-powered` 被連字號邊界擋掉 | 2 | ClickHouse/Langfuse |

### 3.2 修正後仍存在（dev + test）
- **公司簡介在第一個標題之前（前言段）**：例如 "Yugabyte is the company behind YugabyteDB, the … distributed PostgreSQL database" 被算成 PostgreSQL 需求。也有雇主名本身就是技能的情況，例如在 Snowflake、Databricks 的職缺 JD 中命中 Snowflake、Databricks。前言常是唯一的職務描述，整段忽略風險太高，所以未處理。
- **preferred 區段沒被辨識（test 才看到，依規則未修）**：
  - Cloudflare 1952：區段標題可能寫成 "Nice-to-Have"（連字號），而 `_PREFERRED_HDR` 只認空格版 "nice to have"。
  - MongoDB 5194：「is a plus」這類行內語氣。
  - 這些是 test 上 required precision 偏低、preferred recall 只有 0.46 的主因。下一輪應先補 dev 樣本，再修正。
- **遠端範圍（test 才看到）**：
  - Yugabyte 8476 的 location 是 "Remote, US"，但 JD 寫 "Remote, Americas"，目前只看 location 欄位。
  - `GLOBAL_REMOTE` 把 EMEA、international 也當成可在台灣遠端，但 dev 中沒有這類樣本，所以未改 rubric。
- **workplace**：最大誤差來源是 ATS 欄位與 JD 內文不一致。
  - JD 寫 "at least 25% in office"、"#LI-Hybrid"、"office based in Taipei"，ATS 卻是 unknown。
  - 反過來也有：ATS 是 remote，JD 卻沒有任何遠端字樣（Kong、Temporal）。
  - workplace 在擷取時由 `normalize.py` 決定，本次未改，建議下輪從 JD 內文補判。
- **簽證歧義**：Yugabyte 兩筆寫 "unable to sponsor new H-1B visas for candidates outside the United States"，但同時願意辦 H-1B transfer。
  - 標註為 CONFIRMED_AVAILABLE，解析器判為 CONFIRMED_UNAVAILABLE。
  - 對人在台灣的使用者，解析器的結果反而較貼近實際。這屬於標註定義上的歧義，所以兩者都保留，未調整。
- **seniority 只看職稱**：例如 Couchbase 內文寫 "senior individual-contributor role"，PagerDuty 內文寫 "Staff Engineer"，但職稱沒有等級字。
- **日文行內技能詞**：例如「顧客向け」「技術資料の作成」，Customer-facing、Technical Writing 仍漏判。

## 4. 變更內容（皆依 dev 錯誤，最小且可泛化）

`copilot/jobs/parse.py`，extractor 標記 `rules:v1` → **`rules:v2`**：
1. **技能 alias**：
   - Customer-facing：改為「與客戶互動」的片語，例如 customer/client-facing、work with/advise/support … customers、customer meetings/escalations、pre-sales、external developers。不再單獨比對 customers/clients。
   - Technical Writing：加 whitepaper、reference architecture、technical content/collateral/design document、migration guide、architecture decision record、runbook。
   - Replica Sets / HA：加 replication、highly available。
   - Data Pipelines：加 feature/ingestion/streaming/batch pipelines。
   - Troubleshooting：加 debug、root causes。
   - LLM：加 LLM-xxx 連字號複合詞。
   - Go：只在清單語境中、大寫的 "Go"（`Python or Go`、`Go, Java`），不比對動詞。
2. **詞邊界改為 ASCII**：`(?<![A-Za-z0-9_-])…(?![A-Za-z0-9_-])`，日文、中文 JD 中緊鄰 CJK 字元的英文技術名也能命中。
3. **區段**：
   - 新增 `ignore` 區段：公司簡介、福利、EEO、"What you will learn"、"Meet <公司>" 等標題。其中的技能與年資不計。
   - 遇到職務內容標題時結束 ignore，例如 Responsibilities、Overview、You will、the role/team。
   - 新增 preferred 標題 "may also have"，以及 required 標題 "you will have"、"ideal candidate"。
4. **年資**：
   - 忽略 preferred 與 ignore 區段中的年資。
   - 同一子句中有 "ideally"、"preferred" 等軟性詞時也忽略。
   - `experience` 前允許最多 6 個字（原為 4）。
   - 新增日文「N年以上」。
5. **簽證**：`without … sponsorship` 後若接 "for an export license"，不再判為不擔保。
6. **seniority**：intern、internship、new grad 判為 junior。

`copilot/jobs/service.py`：重新解析時改為刪除 `extractor LIKE 'rules:%'` 的舊事實，避免 v1/v2 並存。仍有 256 筆 `rules:v1` 事實屬於已關閉職缺，不會重新評分，予以保留。

**RUBRIC_VERSION 維持 `rubric-v3`**：`engine.py` 的評分邏輯（權重、硬篩、remote_scope）沒有改動，改變的只有輸入事實；解析器版本記錄在 `job_fact.extractor`。dev 中沒有 remote_scope 或 rubric 錯誤可作為修改依據，因此不升版。

`tests/test_jd_annotations.py`（離線）：
- 驗證 fixture 的形狀與來源標記、標籤詞彙、每個非預設標籤皆有證據、所有引文都在摘錄中。
- 檢查 dev/test 各欄位 F1 不低於門檻（略低於實測），並為 v1 的已修錯誤加入回歸案例。

## 5. 限制
- **AI 輔助標籤不等於人工標註，也不等於使用者偏好。**
  - 本集描述的是 JD 寫了什麼，不是使用者覺得適不適合。
  - 使用者自己的 good/maybe/bad 標籤仍在 `/insights`（`job_label`），兩者分開，不互相取代。
  - 標註者與被評估的規則同屬 Claude 生態。雖然標註時不看解析器輸出，仍可能有共同盲點。
- 本次只有 1 位 AI 標註者，未做標註者間一致性（inter-annotator agreement）檢查。邊界判斷包括：
  - Observability 是否算技能。
  - 替代清單是否算 required。
  - 公司簡介與職務描述的分界。
  - workplace 只依 #LI-Hybrid 判斷的情況。

  建議使用者至少抽查 test 的 22 筆。
- 樣本小：dev 41、test 22，明確簽證樣本只有 10 筆，pass_75 母體只有 3 筆。每個欄位的 F1 都有很大的抽樣誤差，test 的 visa F1 只建立在 3 筆明確樣本上。
- dev 的 after 數字是在 dev 上調整的結果，會高估泛化表現；要看泛化能力應以 test 為準。test 上的 preferred 區段漏判、遠端區域範圍問題，依規則留待下一輪。
- 抽樣分層依 rubric-v3 的結果，重新評分後分層可能改變；fixture 中保留了抽樣當時的分數與硬篩原因。
- fixture 只存短摘錄。若解析器新增的規則需要摘錄外的文字，須先執行 `--refresh-excerpts`（需本機 DB）。
