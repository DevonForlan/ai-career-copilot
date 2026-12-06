# Test Plan

## 1. 測試層級

| 層級 | 工具 | 範圍 | 網路/金鑰 |
|---|---|---|---|
| Unit | pytest | 解析、評分、guards、狀態機、outbox | 不需要 |
| Integration（mock） | pytest + `MockTransport` / `MockLLM` | 完整 pipeline（`poc/run_all.py`） | 不需要 |
| Contract（真實樣本） | pytest + `tests/fixtures/jobs_*_sample.json` | 真實 ATS 回應格式回歸 | 不需要（fixture） |
| Live probe（手動） | `python -m poc.run_all --live --board ats:token` | 公開 ATS API 可用性 | 公開網路、免金鑰 |
| Live integration（手動、需授權） | Phase 4+ | LinkedIn / LLM / Gmail 真實呼叫 | 需使用者授權 |
| Evaluation | 人工標註集 | 匹配品質、簽證判定、原創性門檻 | — |

## 2. Phase 0 實際測試結果（2026-12-06）

- `python -m pytest`：**全部通過**（數量與最終結果見 CURRENT_STATE）。
- `python -m poc.run_all`（mock）：所有 PoC 成功；輸出在 `examples/poc_output/`。
- `python -m poc.run_all --live`：Greenhouse(mongodb 432 筆、elastic 366 筆)、Ashby(redis 28 筆)、Lever(spotify 110 筆) 全部 HTTP 200 並成功標準化與評分；延遲 0.3–2.3 秒。
- Live probe 發現的缺陷與修正：工作地點未標示、但位於非目標國家的職缺（例如 Gurugram）原本在地點維度得 0.5，排名偏高 → 改為 0.1，並新增回歸測試 `test_unknown_workplace_outside_targets_scores_low`。

**重要**：LinkedIn、LLM、Gmail 的測試皆為 **MOCK**，不代表真實整合已驗證。

## 3. 測試案例清單（核心）

| ID | 案例 | 類型 | 狀態 |
|---|---|---|---|
| T-SEC-01 | 機密文字被 EgressGate 阻擋並稽核 | unit | ✅ |
| T-SEC-02 | Redact 模式遮蔽 denylist 與 IP | unit | ✅ |
| T-SEC-03 | Provider 資料等級上限 | unit | ✅ |
| T-SEC-04 | DB CHECK：機密不可分享 | unit | ✅ |
| T-SEC-05 | Prompt injection 樣本（來源中的「Ignore previous instructions」）不產生 claim | unit | ✅ |
| T-SEC-06 | 機密測試集 ≥ 50 句（含中文客戶名、內網主機名、各種連線字串） | eval | Phase 1 |
| T-JOB-01..08 | 標準化、去重、upsert 冪等、四態簽證、技能必要/加分、年資、證據驗證、評分 | unit | ✅ |
| T-JOB-09 | 真實樣本 fixture 回歸（3 種 ATS） | contract | Phase 2 |
| T-JOB-10 | 標註集 precision/recall | eval | Phase 2 |
| T-CON-01..05 | brief 引文驗證、好/壞草稿 review、原創性門檻、核准 gate | unit | ✅ |
| T-CON-06 | 原創性門檻校準（10 篇人工判定 copy/ok） | eval | Phase 3 |
| T-PUB-01..07 | OAuth URL/state、token/userinfo、post body/headers、enqueue gate、冪等、429、逾時對帳、4xx、編輯後阻擋、backoff 邊界 | unit | ✅ |
| T-PUB-08 | 真實發布 1 篇（使用者核准） | live | Phase 4 |
| T-RES-01..03 | tailor 真實性、改寫檢查、DOCX | unit | ✅ |
| T-RES-04 | PDF ATS 可解析性 | contract | Phase 5 |
| T-TRK-01..02 | Email 分類、狀態單調冪等 | unit | ✅ |
| T-VIS-01..02 | 三種格式輸出、驗證與一致性 | unit | ✅ |
| T-REL-05 | 備份還原演練（每月） | manual | Phase 1 |

## 4. 評估方法

- **匹配品質**：使用者對 50 筆真實職缺標註「會投 / 可能 / 不投」，計算 rubric 排名的 precision@10 與 Spearman 相關；調整權重時以新的 `rubric_version` 重算並比較。
- **簽證判定**：CONFIRMED_* 的 precision 必須 100%（寧可 NOT_SPECIFIED）；統計 NOT_SPECIFIED 比例作為參考。
- **原創性門檻**：準備 10 組（來源, 草稿），人工判定是否「過度貼近」，選擇使 F1 最高的 overlap/最長共同字串門檻。
- **成效分析**：只報告描述統計與樣本數；不宣稱因果。

## 5. 執行方式

```powershell
.venv\Scripts\python -m pytest                    # 全部離線測試
.venv\Scripts\python -m poc.run_all               # mock 端到端
.venv\Scripts\python -m poc.run_all --live --board greenhouse:mongodb   # 公開職缺 API（唯讀）
```
