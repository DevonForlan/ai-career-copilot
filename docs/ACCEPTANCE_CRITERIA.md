# Acceptance Criteria

格式：`AC-<phase>.<n>` — Given / When / Then。標 ✅ 者已有 Phase 0 自動化測試覆蓋（測試名稱見括號）。

## 2026-12-09 第四輪驗收證據

| 項目 | 證據 | 狀態 |
|---|---|---|
| 真實 LLM 端到端（公開資料） | 6 篇 `claude_cli` 產生（`docs/test_articles/README.md` 每篇成本/耗時/步驟）；`test_pipeline_end_to_end_offline`（離線重現、全部請求為 public、可續跑、匯出完整） | ✅ |
| 來源探索與 SSRF | `test_check_url_refuses*`、`test_redirect_to_private_address_refused`、`test_discover_*`、`test_sanitize_public_replaces_example_secrets`、`test_vendor_github_org_is_not_independent_of_vendor` | ✅ |
| 品質門檻（T-06） | `tests/test_quality.py`（16 組、holdout ≥0.96）；`run_review` 以 quality 為門檻；`test_revision_notes_are_built_from_deterministic_findings`、`test_list_markers_are_not_numeric_claims` | ✅ |
| Prompt injection | `test_injected_source_cannot_become_a_cited_claim` + quality 的 injection 面向 | ✅ |
| 核准與版本 | `test_draft_versions_kept_and_edit_invalidates_approval`、`test_preview_dry_run_never_requires_or_grants_approval` | ✅ |
| 一鍵產生 UI | `test_one_click_pipeline_runs_in_background_with_mock`、`test_round4_pages_render`、`test_ops_labels_never_claim_linkedin_real_without_token` | ✅ |
| 去重可復原 | `test_dedupe_reversible_and_never_verifies`、`test_rules_only_run_never_auto_applies`；實際 39 組 → 26 自動合併 / 13 待審 | ✅ |
| OCR | 合成 PDF 準確率 0.97–1.0；實際掃描履歷 2 頁 33 行（只記錄計數）；`test_ocr_quality_flags` | ✅ |
| Master Resume + ATS（T-07） | `test_master_years_docx_and_zh_twin`、`test_parse_ym_and_union`、`test_ats_check_flags_lookalike_characters`；實際中英 × 4 解析器通過 | ✅ |
| JD 標註/匹配 | `tests/test_jd_annotations.py`（63 筆、dev/test F1 門檻）；`test_remote_scope_regions`（rubric-v4） | ✅（使用者偏好標註 T-05 ◐） |
| 求職流程 E2E | `scripts/e2e_application.py`：3 個真實職缺、合成人設，狀態停在 preparing；`test_coach_star_accepts_explicit_labels` | ✅ |
| 每日背景流程 | `test_runner_resumes_retries_and_logs`、`test_runner_lock_prevents_overlap`、`test_daily_draft_off_by_default`；Task Scheduler 實測 exit 0、271 秒、無視窗 | ✅ |
| Zip bomb / commit 閘門 | `test_zip_bomb_member_refused`、`test_zip_traversal_names_never_written_to_disk`、`test_commit_gate_patterns` | ✅ |

## 2026-12-07 驗收證據（Phase 1–5 可操作版本）

| AC | 證據 |
|---|---|
| AC-X.4 | `scripts/check_commit.py --all`（本機 pre-commit 已啟用；CI 待 O-15）+ `.githooks/pre-commit`；`test_commit_gate_patterns` |
| AC-X.5 | `python -m pytest` 105 passed，離線、MemoryBackend 取代 Credential Manager |
| AC-1.1 | ◐ 實際啟動 `copilot.cli serve`：`/healthz` 200、外部 Host 403；伺服器只綁 127.0.0.1。`start.bat` 的 hash/安裝邏輯已分段實測；完整雙擊流程待使用者確認 |
| AC-1.2 | `test_import_linkedin_export`、`test_import_is_idempotent`、`test_user_edits_survive_reimport_flags`（合成 zip、真實欄位名）；真實匯出檔待 O-01 |
| AC-1.3 | `test_oauth_token_encrypted_at_rest`、`test_secrets_never_expose_values`、`test_secret_store_unavailable_has_no_plaintext_fallback`、`test_settings_save`（頁面只顯示 set/not set） |
| AC-1.4 | `test_backup_restore_roundtrip`、`test_prune_backups`、`test_cli_db_init_and_backup` |
| AC-1.5 | 實測：暫存含 `sk-ant-…` 的檔案 → `git commit` 被 pre-commit 阻擋（exit 1） |
| AC-2.7 | ◐ 每家公司失敗獨立回報（`test_fetch_error_is_reported_not_raised`）；live 48/48 OK；連續 7 天待排程啟用 |
| AC-3.3 | 另有 `test_editing_approved_post_revokes_approval`、`test_confidential_draft_can_never_be_approved` |
| AC-3.5 | ◐ ≤3000 字元與 References 由 review 檢查；hashtags/建議時間/建議配圖未做 |
| AC-4.6 | ✗ 需使用者建立 Developer App 並授權（O-07）；`test_live_publish_requires_token_and_code`、`test_oauth_state_is_checked` 以 MockTransport 覆蓋流程 |
| AC-4.7 | Dashboard 在 token 剩 <7 天時顯示提醒；`PS.status().token_days_left` |
| 5.x | `test_resume_only_uses_allowed_verified_records`、`test_tracker_flow`、`test_job_app_resume_flow` |

## 2026-12-07 第三輪驗收證據（Phase 6 擴充）

| 項目 | 證據 | 狀態 |
|---|---|---|
| 繁中 UI（D-011） | 17 個既有範本 + 7 個新範本繁中化；狀態值以 `zh` filter 顯示中文、送出值不變 | DONE |
| 履歷匯入（O-05） | `tests/test_phase6.py::test_resume_import_*`；真實 6 檔 → 80 筆未驗證紀錄（只看計數） | DONE（待本人審閱） |
| AC-3.5 hashtags / 建議時間 / 中文對照 | `test_extras_hashtags_and_times`；中文對照在 mock 下標 MOCK | DONE（翻譯品質需真實 LLM） |
| 圖片貼文 + dry run | `test_image_bound_to_approval`、`test_live_publish_with_image_uploads_then_posts`（MockTransport：POST→PUT→POST） | DONE（未對 LinkedIn 實測） |
| 自動選題 + 多來源 | `test_topic_refresh_and_use`；live：MongoDB blog + AWS Database blog RSS，18 個題目（8 需求 + 10 RSS） | DONE |
| Premium / InMail | `test_inmail_ledger_and_grant_cap`；`/premium` | DONE（方案待本人確認） |
| 評分校準 | `test_calibration_auc`；`/insights#calibration` | 介面 DONE；需 ≥50 筆標註 |
| 求職信 / 應徵包 | `test_cover_letter_only_uses_allowed_records_and_lists_gaps`（zip 含 resume.docx/md、cover_letter.md、CHECKLIST.md） | DONE（不投遞） |
| Gmail / Calendar | `.ics` 測試 `test_ics_export`；mock 信箱 | Calendar 替代 DONE；Gmail BLOCKED（本人 OAuth） |
| 英語面試 / 課程推薦 | `test_interview_questions_and_feedback`；課程 34 個官方連結，32 個 HTTP 200（2 個對腳本回 403） | DONE |
| 職涯分析 Dashboard | `/insights`（技能需求/缺口、地點、簽證、硬篩原因、分數分布、公司、漏斗） | DONE |
| 真實 LLM | `claude_cli` 公開合成句 1 次（US$0.000126）；EgressGate 擋 personal | PARTIAL（預設仍 mock） |
| Live ATS 回歸 | 60 家全部成功，9,114 筆開放職缺；rubric-v3 後 2,149 通過硬篩、464 ≥60 | DONE |
| Web smoke | 實際啟動：15 個頁面 200；`/jobs` 0.4 s；外部 Host 403；跨站 POST 403 | DONE |
| 測試 | `pytest` 134 passed（離線） | DONE |

## 跨階段（永遠適用）

| ID | 條件 |
|---|---|
| AC-X.1 ✅ | Given 一段含客戶名（denylist）、私有 IP、連線字串或 API key 的文字，When 送往外部 LLM，Then 呼叫被阻擋、provider 未收到任何請求、`llm_audit` 記錄 `blocked=1`（`test_egress_gate_blocks_and_audits`） |
| AC-X.2 ✅ | Given provider 上限為 `public`，When 送出 `personal` 等級資料，Then 阻擋（`test_provider_data_level_ceiling`） |
| AC-X.3 ✅ | Given KB 條目為 `confidential`，When 嘗試標為 allowed_for_llm/resume/public，Then DB 拒絕（`test_schema_invariant_confidential_never_shareable`） |
| AC-X.4 ✅ | `git ls-files` 中不存在 `private/`、`data/`、`*.db`、`.env`；CI 檢查 |
| AC-X.5 ✅ | 所有 pytest 不需網路與金鑰即可通過 |

## Phase 1 — Foundation & KB
| ID | 條件 |
|---|---|
| AC-1.1 | `start.bat` 啟動後 `http://127.0.0.1:8000` 可開啟 Dashboard；從區網其他裝置無法連線 |
| AC-1.2 ✅ | 匯入官方 LinkedIn 匯出 zip 後，Positions/Skills/Education/Certifications 轉為 KB 條目，預設 `confidentiality=private`、`verification=self_reported`、allowed_* = 0 |
| AC-1.3 ✅ | API key 與 Fernet 金鑰只存在 Windows Credential Manager；`data/copilot.db` 中 token 欄位為密文 |
| AC-1.4 ✅ | `copilot db backup` 產生的檔案可還原且 `PRAGMA integrity_check = ok`、各表筆數一致 |
| AC-1.5 ✅ | 嘗試 commit 含 `sk-ant-…` 字串的檔案時 pre-commit 阻擋 |

## Phase 2 — Jobs
| ID | 條件 |
|---|---|
| AC-2.1 ✅ | 同一批職缺 upsert 兩次，`job` 筆數不變（`test_upsert_idempotent`） |
| AC-2.2 ✅ | 同一職缺出現在兩個來源時只保留一筆（`test_cross_source_dedup`） |
| AC-2.3 ✅ | 簽證判定只會是 4 種狀態；沒有明確語句時為 `NOT_SPECIFIED` 且無證據；不得因公司規模推論（`test_visa_four_states`） |
| AC-2.4 ✅ | 每個 JD 事實都有逐字存在於 JD 的證據；LLM 事實若證據不存在則丟棄（`test_llm_fact_evidence_must_exist`） |
| AC-2.5 ✅ | 匹配報告各維度權重和為 1、分數 0–100、明確「不贊助」為 hard fail、缺少技能列入「不得宣稱」（`test_match_is_explainable_and_ranks_sensibly`） |
| AC-2.6 | 人工標註 50 筆職缺：簽證判定 CONFIRMED_* 的 precision = 100%；必要技能抽取 recall ≥ 80% |
| AC-2.7 | 排程連續 7 天成功；任一來源失敗不影響其他來源；失敗在 Dashboard 可見 |

## Phase 3 — Content
| ID | 條件 |
|---|---|
| AC-3.1 ✅ | Brief 中每條 claim 的 quote 逐字存在於指定來源；捏造或被注入的 claim 被丟棄並列於 `rejected`（`test_brief_drops_unverifiable_quotes`） |
| AC-3.2 ✅ | Review 偵測：未解析引用、未引用的數字/版本句、未對應 verified KB 的第一人稱經歷宣稱、機密、原創性超標（`test_review_bad_draft_fails_every_check`） |
| AC-3.3 ✅ | 機器不能核准；核准後編輯即失效（`test_workflow_approval_gate`） |
| AC-3.4 ✅ | 技術圖由同一 spec 產生 SVG/Mermaid/DOT；圖中元件未在文中提及時標示（`test_diagram_*`） |
| AC-3.5 | 草稿 ≤ 3000 字元；附 References、Hashtags、建議配圖、建議發布時間、查核報告 |
| AC-3.6 | 從選題到可核准草稿，使用者實測 ≤ 90 分鐘（3 篇平均） |

## Phase 4 — Publishing
| ID | 條件 |
|---|---|
| AC-4.1 ✅ | 未核准文章無法進入 outbox（`test_unapproved_post_cannot_be_enqueued`） |
| AC-4.2 ✅ | 同一核准文字重複 enqueue/重跑只會送出一次（`test_enqueue_is_idempotent_and_publish_succeeds`） |
| AC-4.3 ✅ | 429 依 Retry-After 延後重試（`test_429_backoff_then_success`）；其他 4xx 永久失敗（`test_permanent_4xx`） |
| AC-4.4 ✅ | 逾時進入 `needs_reconcile`，永不自動重試，人工確認後才結案（`test_timeout_goes_to_reconcile_not_retry`） |
| AC-4.5 ✅ | enqueue 後修改文字 → 不送出（`test_edit_after_enqueue_blocks_send`） |
| AC-4.6 | 真實環境：使用者授權後成功發布 1 篇文字貼文與 1 篇圖片貼文，`external_id` 已記錄（需使用者本人操作） |
| AC-4.7 ✅ | Token 到期前 7 天 Dashboard 提醒 |

## Phase 5 — Application
| ID | 條件 |
|---|---|
| AC-5.1 ✅ | Tailored 履歷不含 confidential / unverified 條目，且列出排除原因（`test_tailor_respects_truthfulness_and_confidentiality`） |
| AC-5.2 ✅ | LLM 改寫若新增數字或技能則被拒（`test_rewrite_guard`） |
| AC-5.3 ✅ | DOCX 為單欄、標準標題、無表格/圖片（`test_docx_written`） |
| AC-5.4 | PDF 可由常見 ATS 解析器正確抽出文字（以 2 種開源解析器驗證） |
| AC-5.5 ✅ | Email 狀態更新冪等且單調（`test_email_status_updates_are_idempotent_and_monotonic`） |
