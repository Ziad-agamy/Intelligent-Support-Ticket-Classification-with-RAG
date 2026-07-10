# Tasks: RAG Evaluation Framework

**Input**: Design documents from `specs/001-rag-evaluation/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: OPTIONAL - no automated test framework configured per AGENTS.md

**Organization**: Tasks grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description with file path`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure for evaluation module

- [X] T001 Create `backend/app/evaluation/` directory with `__init__.py`
- [X] T002 Create `backend/evaluation/dataset/` and `backend/evaluation/results/` directories
- [X] T003 Add `ragas`, `scipy`, `statsmodels`, `langchain-ollama` to `backend/requirements.txt`
- [X] T004 [P] Verify existing `rag_artifacts/bm25_by_type.pkl` contains `__all__` BM25 index for Condition B
- [X] T005 [P] Verify `clean.csv` exists and has expected columns (question, answer, category, row_id)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Modify `backend/app/rag/retriever.py` to accept `use_category_filter` parameter controlling Pinecone metadata filter and BM25 index selection (`__all__` when False)
- [X] T007 Modify `backend/app/core/pipeline.py` to pass `use_category_filter` through to retriever (default True for production)
- [X] T008 Create `backend/app/evaluation/__init__.py` exporting public module interfaces
- [X] T009 Create shared `PipelineFactory` in `backend/app/evaluation/runner.py` that builds identical pipeline instances for both conditions (same embeddings, reranker, LLM, prompt, top-k, temperature, seed)
- [X] T010 Verify `backend/.env` contains `OLLAMA_API_KEY` for hosted Ollama judge model
- [X] T011 Verify Ollama is running with `minimax-m3:cloud` model pulled

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 — Evaluation Dataset Creation (Priority: P1) 🎯 MVP

**Goal**: Create a frozen, versioned 100-question evaluation dataset (`ticket_eval_v1.jsonl`) via hybrid synthetic+human review from `clean.csv`

**Independent Test**: `ticket_eval_v1.jsonl` exists with ≥100 questions, each having `id`, `question`, `true_category`, `reference_answer`, `reference_contexts` (with `clean_csv_row_id`), `metadata.json` with SHA256 hash matches file

### Implementation Tasks

- [X] T011 [US1] Create `backend/app/evaluation/dataset.py` with `EvaluationQuestion`, `ReferenceContext` Pydantic models per data-model.md
- [X] T012 [US1] Implement `create_dataset()` function using RAGAS `TestsetGenerator` with LangChain `CSVLoader` on `clean.csv`
- [X] T013 [US1] Add human review CLI loop: present candidates, collect edited `reference_answer`, confirm `true_category`, select `reference_contexts` by row ID
- [X] T014 [US1] Implement dataset freeze: write JSONL + `metadata.json` with version, SHA256, category distribution, ambiguous count, timestamp
- [X] T015 [US1] Add `load_dataset()` and `verify_dataset_integrity()` functions (SHA256 check)
- [X] T016 [US1] Create CLI entry point: `python -m app.evaluation.dataset --n 100 --output evaluation/dataset/ticket_eval_v1.jsonl --metadata evaluation/dataset/metadata.json`
- [X] T017 [US1] Add `--clean-csv` argument defaulting to `../data/clean.csv`; `--seed` for reproducible generation

### Acceptance Criteria (from spec)
- [X] FR-001: Dataset created with 100 questions (configurable, ≥50 floor)
- [X] FR-001: Hybrid method (RAGAS TestsetGenerator + human review) implemented
- [X] FR-001: Each question has `question`, `reference_answer`, `reference_contexts` with `clean.csv` row IDs, `true_category`
- [X] NFR-001: Dataset frozen before any condition runs (verified by SHA256 in metadata)
- [X] NFR-005: Default 100 questions, configurable, ≥50 floor
- [X] NFR-006: Category distribution stratified across SVM categories, ambiguous questions included

---

## Phase 4: User Story 2 — Dual-Condition Pipeline Execution (Priority: P1)

**Goal**: Run full RAG pipeline under both conditions (A=with classifier, B=without) on same frozen dataset, capturing all intermediate outputs

**Independent Test**: `condition_a_outputs.jsonl` and `condition_b_outputs.jsonl` exist with 100 entries each, matching `question_id`s, Condition A has `predicted_category`, both have `retrieved_contexts` and `generated_answer`

### Implementation Tasks

- [X] T018 [US2] Create `backend/app/evaluation/runner.py` with `PipelineOutput`, `RetrievedContext` Pydantic models per data-model.md
- [X] T019 [US2] Implement `run_condition(dataset_path, condition, output_path, use_category_filter, pipeline)` function
- [X] T020 [US2] Add rate limiting: configurable `--delay` between requests (default 0.5s), `--batch-size` for progress logging
- [X] T021 [US2] Implement `run_both_conditions()` convenience function using shared pipeline instance
- [X] T022 [US2] Add structured logging: request_id, latency_ms, error_class for each question
- [X] T023 [US2] Create CLI entry point: `python -m app.evaluation.runner --dataset <path> --condition A|B --output <path> --delay 0.5`
- [X] T024 [US2] Handle empty retrieval gracefully: log warning, store empty `retrieved_contexts`, continue

### Acceptance Criteria (from spec)
- [X] FR-002: Two retrieval modes via `use_category_filter` boolean (True=Condition A, False=Condition B)
- [X] FR-003: Full pipeline executes for every question under both conditions
- [X] FR-003: Captures `predicted_category` (A only), `retrieved_contexts`, `generated_answer`
- [X] NFR-002: All components except classifier filter identical between conditions (shared pipeline)
- [X] NFR-004: Raw outputs saved before scoring (JSONL files)
- [X] Edge case: Empty retrieval handled (score = 0 or NaN, documented)
- [X] Edge case: API rate limits respected via `--delay` and batching

---

## Phase 5: User Story 3 — RAGAS Metric Scoring (Priority: P1)

**Goal**: Score both condition outputs using RAGAS with 5 metrics, using Ollama `minimax-m3:cloud` as judge

**Independent Test**: `ragas_scores.csv` exists with 200 rows (100 questions × 2 conditions), columns: `question_id`, `condition`, `context_precision`, `context_recall`, `faithfulness`, `answer_relevancy`, `answer_correctness`, `judge_model`

### Implementation Tasks

- [X] T025 [US3] Create `backend/app/evaluation/scorer.py` with `RAGASScoreRecord` Pydantic model per data-model.md
- [X] T026 [US3] Implement `score_outputs(condition_a_path, condition_b_path, dataset_path, judge_llm, output_path)` function
- [X] T027 [US3] Configure RAGAS with custom judge: `ChatOllama(model="minimax-m3:cloud", api_key=OLLAMA_API_KEY)` via LangChain
- [X] T028 [US3] Load dataset for `reference_answer` and `reference_contexts` needed by RAGAS
- [X] T029 [US3] Compute all 5 metrics: `context_precision`, `context_recall`, `faithfulness`, `answer_relevancy`, `answer_correctness`
- [X] T030 [US3] Write CSV with columns: `question_id`, `condition`, `context_precision`, `context_recall`, `faithfulness`, `answer_relevancy`, `answer_correctness`, `judge_model`
- [X] T031 [US3] Create CLI entry point: `python -m app.evaluation.scorer --outputs <a_path> <b_path> --judge ollama:minimax-m3:cloud --metrics all --output <path>`
- [X] T032 [US3] Handle NaN scores from empty retrieval: document in output, don't crash

### Acceptance Criteria (from spec)
- [X] FR-004: All 5 RAGAS metrics computed for every question in both conditions
- [X] NFR-003: Judge LLM = Ollama `ChatOllama(model="minimax-m3:cloud")` via `OLLAMA_API_KEY`, distinct from Groq generator
- [X] NFR-003: Same judge model and parameters used for both conditions
- [X] FR-004 acceptance: `context_precision` and `context_recall` computable (reference contexts exist)

---

## Phase 6: User Story 4 — Statistical Hypothesis Testing (Priority: P1)

**Goal**: Run paired statistical tests on per-question metric deltas with Benjamini-Hochberg FDR correction

**Independent Test**: `statistical_results.json` exists with 5 `StatisticalResult` objects, each with p-value, effect size, significance verdict, test used, plus secondary slice analysis (correct vs incorrect classifier)

### Implementation Tasks

- [X] T033 [US4] Create `backend/app/evaluation/stats.py` with `StatisticalResult` Pydantic model per data-model.md
- [X] T034 [US4] Implement `analyze_scores(scores_path, output_path, alpha=0.05, correction='benjamini-hochberg')` function
- [X] T035 [US4] Load `ragas_scores.csv`, pivot to wide format (question_id × condition × metric)
- [X] T036 [US4] For each metric: compute deltas (A - B), run Shapiro-Wilk on deltas
- [X] T037 [US4] Select test: if Shapiro p > 0.05 → paired t-test (`scipy.stats.ttest_rel`); else → Wilcoxon (`scipy.stats.wilcoxon`)
- [X] T038 [US4] Collect raw p-values across 5 metrics, apply Benjamini-Hochberg via `statsmodels.stats.multitest.multipletests(method='fdr_bh')`
- [X] T039 [US4] Compute effect sizes: Cohen's d for t-test, rank-biserial correlation for Wilcoxon
- [X] T040 [US4] Add secondary slice: partition Condition A by `predicted_category == true_category`, run same analysis per slice
- [X] T041 [US4] Write `statistical_results.json` with all fields: metric_name, means, delta, p_value, p_value_adjusted, effect_size, effect_size_interpretation, significant, test_used, shapiro_p_value, slice_analysis
- [X] T042 [US4] Create CLI entry point: `python -m app.evaluation.stats --scores <path> --correction benjamini-hochberg --alpha 0.05 --output <path>`

### Acceptance Criteria (from spec)
- [X] FR-005: Paired statistical tests on per-question metric deltas
- [X] FR-005: t-test or Wilcoxon selected by Shapiro-Wilk on deltas
- [X] FR-005: Benjamini-Hochberg (FDR) correction across 4-5 metrics
- [X] FR-005: Report includes per-metric mean/median, p-value, effect size, significance verdict at α=0.05
- [X] FR-005: Secondary slice by classifier correct/incorrect included
- [X] NFR-007: α = 0.05 configurable; effect size reported alongside p-values

---

## Phase 7: User Story 5 — Final Report Generation (Priority: P2)

**Goal**: Generate single readable markdown report summarizing experiment for stakeholder decision-making

**Independent Test**: `report.md` exists at `backend/evaluation/results/report.md` with dataset summary, metric tables, statistical results, secondary slice, and plain-language conclusion

### Implementation Tasks

- [X] T043 [US5] Create `backend/app/evaluation/report.py` with `generate_report()` function
- [X] T044 [US5] Load dataset metadata, RAGAS scores CSV, statistical results JSON
- [X] T045 [US5] Build report sections:
  - Dataset Summary: size, version, hash, category distribution, ambiguous count
  - Per-Condition Metric Tables: mean ± std for each of 5 metrics
  - Statistical Results: p-values (raw + adjusted), effect sizes, significance, test used
  - Secondary Slice: correct vs incorrect classifier breakdown
  - **Plain-Language Conclusion**: one paragraph answering "does the classifier improve quality?"
- [X] T046 [US5] Format tables in Markdown (GitHub-flavored)
- [X] T047 [US5] Create CLI entry point: `python -m app.evaluation.report --results <stats.json> --scores <scores.csv> --dataset <dataset.jsonl> --output <report.md>`
- [X] T048 [US5] Ensure conclusion template: "The SVM classifier [does/does not] significantly improve retrieval/answer quality (context_precision: p=X.XX, d=X.XX; ...). Effect sizes are [small/medium/large]. Recommendation: [keep/remove] the category filter in production."

### Acceptance Criteria (from spec)
- [X] FR-006: Report at `backend/evaluation/results/report.md` with all required sections
- [X] FR-006: Contains dataset summary, metric tables, statistical results, secondary slice, plain-language conclusion
- [X] FR-006 acceptance: Non-technical stakeholder can answer "does the classifier improve quality?" without interpreting p-values

---

## Phase 8: CLI Orchestrator & Cross-Cutting Concerns

**Purpose**: End-to-end orchestration and production readiness

- [X] T049 Create `backend/app/evaluation/main.py` with `run_all()` command executing Steps 1-5 sequentially
- [X] T050 Add `--skip-dataset` flag to `main.py` for re-running conditions/scoring/stats/report on existing dataset
- [X] T051 [P] Add structured logging to all evaluation modules (request_id, latency_ms, error_class) per Constitution V.Observability
- [X] T052 [P] Verify FR-007: `/support/submit` endpoint default behavior unchanged (`use_category_filter=True`)
- [X] T053 [P] Add error handling: graceful degradation on Ollama/Groq/Cohere failures with structured error output
- [X] T054 [P] Document evaluation workflow in `backend/evaluation/README.md` (or update `quickstart.md`)
- [X] T055 [P] Populate `backend/evaluation/test_queries.json` with 10-20 representative queries from frozen dataset (one per category + ambiguous) for Constitution II regression gate
- [X] T056 [P] Add regression evaluation script `backend/app/evaluation/regression.py` that runs pipeline on test_queries.json and compares outputs to baseline (exact match on generated_answer)
- [X] T057 Update `main.py` with `--regression` flag to run regression evaluation before merge

---

## Dependency Graph (User Story Completion Order)

```
Phase 1: Setup (T001-T005)
    ↓
Phase 2: Foundational (T006-T011) ← BLOCKS ALL STORIES
    ↓
Phase 3: US1 Dataset (T011-T017) → produces ticket_eval_v1.jsonl
    ↓
Phase 4: US2 Runner (T018-T024) ← requires US1 dataset
    ↓
Phase 5: US3 Scorer (T025-T032) ← requires US2 outputs
    ↓
Phase 6: US4 Stats (T033-T042) ← requires US3 scores
    ↓
Phase 7: US5 Report (T043-T048) ← requires US4 stats + US3 scores + US1 dataset
    ↓
Phase 8: Orchestrator (T049-T054)
```

**Story Dependencies**:
- US2 → depends on US1 (dataset)
- US3 → depends on US2 (pipeline outputs)
- US4 → depends on US3 (RAGAS scores)
- US5 → depends on US1, US3, US4 (dataset + scores + stats)

---

## Parallel Execution Opportunities

**Within each story, these tasks can run in parallel [P]**:
- US1: T011 (models) + T012 (generator) can start together
- US2: T018 (models) + T019 (runner logic) can start together
- US3: T025 (models) + T026 (scorer logic) can start together
- US4: T033 (models) + T034 (stats logic) can start together
- US5: T043 (report logic) + T044 (data loading) can start together

**Across stories (after dependencies met)**:
- After US1 complete: US2 can start
- After US2 complete: US3 can start
- After US3 complete: US4 can start
- After US3 + US4 complete: US5 can start

---

## Independent Test Criteria per Story

| Story | Test Command | Expected Output |
|-------|--------------|-----------------|
| US1 | `python -m app.evaluation.dataset --n 5 --output test.jsonl` | `test.jsonl` (5 questions), `test_metadata.json` (hash matches) |
| US2 | `python -m app.evaluation.runner --dataset test.jsonl --condition A --output out_a.jsonl` | `out_a.jsonl` (5 outputs with predicted_category) |
| US3 | `python -m app.evaluation.scorer --outputs out_a.jsonl out_b.jsonl --judge ollama:minimax-m3:cloud --output scores.csv` | `scores.csv` (10 rows × 5 metrics) |
| US4 | `python -m app.evaluation.stats --scores scores.csv --output stats.json` | `stats.json` (5 StatisticalResult objects) |
| US5 | `python -m app.evaluation.report --results stats.json --scores scores.csv --dataset test.jsonl --output report.md` | `report.md` with conclusion paragraph |

---

## Suggested MVP Scope

**MVP = User Stories 1-4 only** (P1 stories)

- US1: Dataset creation (foundation)
- US2: Dual-condition execution (core experiment)
- US3: RAGAS scoring (measurement)
- US4: Statistical testing (decision)

**US5 (Report)** is P2 — can be deferred; raw statistical results JSON is machine-readable and sufficient for technical decision-making.

---

## Task Format Validation

All tasks follow required checklist format:
- ✅ Checkbox: `- [ ]`
- ✅ Task ID: `T001`, `T002`, ... sequential
- ✅ [P] marker: Only where parallelizable (different files, no dependencies)
- ✅ [Story] label: Required for story phases (US1-US5), absent for Setup/Foundational/Polish
- ✅ Description: Clear action with exact file path
- ✅ File paths: Use `backend/app/evaluation/` and `backend/evaluation/` per plan.md

---

## Extension Hooks

**Optional Hook**: git
Command: `/speckit.git.commit`
Description: Auto-commit after task generation

Prompt: Commit task list changes?
To execute: `/speckit.git.commit`