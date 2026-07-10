# Feature Specification: RAG Evaluation Framework

**Feature Branch**: `001-rag-evaluation`

**Created**: 2026-07-10

**Status**: Draft

**Input**: User description: "Analyze the plan evaluation-plan.md then create a detailed specification for it. The purpose is to evaluate the RAG system using ragas and to know how does it work with and without the ML model to decide whether the ML model is increasing the accuracy of the rag system or not."

---

## Clarifications

### Session 2026-07-10

- Q: Dataset creation method? → A: Hybrid — synthetic generation (RAGAS TestsetGenerator from `clean.csv`) plus human review of reference answers and `clean.csv` row-ID traceability.
- Q: Target dataset size N? → A: 100 questions (configurable, ≥50 floor preserved).
- Q: RAGAS judge LLM? → A: Ollama provider via `ChatOllama(model="minimax-m3:cloud")` using `OLLAMA_API_KEY` (distinct from the Groq generator; no new API key).
- Q: Include `answer_correctness` metric? → A: Yes — enabled because the hybrid dataset yields high-trust reference answers.
- Q: Multiple-comparisons correction method? → A: Benjamini-Hochberg (FDR) across the 4–5 simultaneous metric tests.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Evaluation Dataset Creation (Priority: P1)

As a **system evaluator**, I want to **create a frozen, versioned ground-truth evaluation dataset** so that I can reliably compare RAG pipeline outputs under controlled conditions.

**Why this priority**: Without a fixed dataset, any comparison between conditions is invalid. The dataset must exist before any evaluation runs.

**Independent Test**: Dataset file `backend/evaluation/dataset/ticket_eval_v1.jsonl` exists, contains ≥50 questions stratified across all SVM categories, each with `question`, `reference_answer`, `reference_contexts` (traceable to `clean.csv` row IDs), and `true_category` label.

**Acceptance Scenarios**:

1. **Given** the `clean.csv` knowledge base exists, **When** the dataset generation process runs, **Then** a JSONL file is produced with one object per question containing all required fields.
2. **Given** the generated dataset, **When** inspected, **Then** every category the SVM was trained on appears at least once, and ambiguous/boundary questions are intentionally included.
3. **Given** the dataset file, **When** re-read on subsequent runs, **Then** the content is identical (frozen/versioned).

---

### User Story 2 — Dual-Condition Pipeline Execution (Priority: P1)

As a **system evaluator**, I want to **run the full RAG pipeline under both conditions (with/without classifier)** on the same question set so that I capture identical inputs with only the classifier presence varying.

**Why this priority**: This is the core experiment — isolating the classifier's effect by holding all other variables constant.

**Independent Test**: Running the evaluation script produces two output files (Condition A and Condition B) with matching question IDs, each containing `predicted_category` (A only), `retrieved_contexts`, and `generated_answer`.

**Acceptance Scenarios**:

1. **Given** a question from the frozen dataset, **When** run under Condition A (default), **Then** the SVM classifier is invoked, Pinecone query includes the predicted category metadata filter, and the per-category BM25 index is used.
2. **Given** the same question, **When** run under Condition B (flag `use_category_filter=False`), **Then** the SVM classifier is NOT invoked, Pinecone query has NO metadata filter, and the `__all__` BM25 index is used.
3. **Given** both runs complete, **Then** every other pipeline component (embeddings, reranker, LLM, prompt, temperature, top-k) is identical between conditions.

---

### User Story 3 — RAGAS Metric Scoring (Priority: P1)

As a **system evaluator**, I want to **score both condition outputs using the full RAGAS metric suite** so that I obtain per-question, per-condition scores for context_precision, context_recall, faithfulness, answer_relevancy, and optionally answer_correctness.

**Why this priority**: These metrics quantify the downstream effect of the classifier on retrieval and answer quality.

**Independent Test**: Scoring script reads raw outputs from Story 2 and produces a CSV/JSON with columns: `question_id`, `condition` (A|B), `context_precision`, `context_recall`, `faithfulness`, `answer_relevancy`, `answer_correctness` (if enabled).

**Acceptance Scenarios**:

1. **Given** raw outputs from both conditions, **When** the RAGAS scorer runs, **Then** all four core metrics are computed for every question in both conditions.
2. **Given** the RAGAS judge LLM is configured, **When** scoring runs, **Then** the same judge model and parameters are used for both conditions.
3. **Given** reference contexts exist in the dataset, **Then** `context_precision` and `context_recall` are computable (not null).

---

### User Story 4 — Statistical Hypothesis Testing (Priority: P1)

As a **system evaluator**, I want to **run paired statistical tests on the per-question metric deltas** so that I can determine whether the classifier's effect is statistically significant and practically meaningful.

**Why this priority**: Raw metric averages are insufficient; we need a rigorous yes/no answer with effect size.

**Independent Test**: Stats script reads paired scores, runs Shapiro-Wilk on deltas, selects paired t-test or Wilcoxon signed-rank test, applies multiple-comparisons correction, and outputs p-values, effect sizes, and a plain-language conclusion.

**Acceptance Scenarios**:

1. **Given** paired scores for a metric, **When** deltas are approximately normal, **Then** paired t-test is used; otherwise Wilcoxon signed-rank test.
2. **Given** 4–5 metrics tested simultaneously, **Then** Bonferroni or Benjamini-Hochberg correction is applied to control family-wise error rate.
3. **Given** test results, **Then** report includes: per-metric mean/median, p-value, effect size (Cohen's d or rank-biserial), and significance verdict at α=0.05.
4. **Given** the secondary slice (classifier correct vs. incorrect), **Then** results are also broken down by this dimension as a sanity check.

---

### User Story 5 — Final Report Generation (Priority: P2)

As a **system evaluator**, I want a **single readable report** summarizing the experiment so that stakeholders can understand the conclusion without reading code or raw data.

**Why this priority**: The deliverable is a decision artifact — "does the classifier help?"

**Independent Test**: Report file exists at `backend/evaluation/results/report.md` and contains dataset summary, metric tables, statistical results, secondary slice analysis, and a plain-language conclusion.

**Acceptance Scenarios**:

1. **Given** all prior steps complete, **When** report generates, **Then** it includes: dataset size/category distribution, per-condition per-metric summary statistics, statistical test outcomes with effect sizes, correct/incorrect classifier slice, and a one-paragraph conclusion.
2. **Given** the report, **When** read by a non-technical stakeholder, **Then** they can answer "does the classifier improve quality?" without needing to interpret p-values themselves.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST provide a frozen, versioned evaluation dataset (`ticket_eval_v1.jsonl`) with **100** questions (configurable, ≥50 floor), each having `question`, `reference_answer`, `reference_contexts` (with `clean.csv` row IDs), and `true_category`. Dataset is produced by a **hybrid method**: RAGAS TestsetGenerator synthesizes candidates from `clean.csv`, then human review curates reference answers and confirms `clean.csv` row-ID traceability.
- **FR-002**: System MUST support two retrieval modes via a single `use_category_filter` boolean flag in the retriever:
  - `True` (default, Condition A): SVM classify → Pinecone metadata filter → per-category BM25
  - `False` (Condition B): Skip classifier → Pinecone no filter → `__all__` BM25
- **FR-003**: System MUST execute the full RAG pipeline (retrieve → rerank → generate) for every question in the dataset under both conditions, capturing all intermediate outputs (predicted category, retrieved contexts, generated answer).
- **FR-004**: System MUST score all outputs using RAGAS with metrics: `context_precision`, `context_recall`, `faithfulness`, `answer_relevancy`, and `answer_correctness` (enabled — the hybrid dataset provides high-trust reference answers).
- **FR-005**: System MUST run paired statistical hypothesis tests (t-test or Wilcoxon) on per-question metric deltas between conditions, with **Benjamini-Hochberg (FDR)** multiple-comparisons correction across the 4–5 simultaneous metric tests.
- **FR-006**: System MUST generate a final report with dataset summary, metric comparisons, statistical results, secondary slice analysis, and a plain-language conclusion.
- **FR-007**: The production `/support/submit` endpoint behavior MUST remain unchanged (default `use_category_filter=True`).

### Current Production Endpoint Behavior (for FR-007 Verification)

`POST /support/submit` currently:
1. Accepts `SupportFormInput` (first_name, last_name, email, phone, question)
2. Invokes full RAG pipeline with `use_category_filter=True` (default)
3. Returns `{id, llm_response, created_at}` where `llm_response` is the generated answer
4. Logs request with structured logging (request_id, latency_ms)
5. Stores query in PostgreSQL `queries` table

**Verification**: After evaluator changes, run existing API with a sample question and confirm response format, latency, and database write are unchanged.

### Non-Functional Requirements

- **NFR-001**: The evaluation dataset MUST be frozen before any condition runs — same file used for both conditions.
- **NFR-002**: All pipeline components except the classifier filter MUST be identical between conditions (same embeddings, reranker, LLM, prompt, top-k, temperature, seed).
- **NFR-003**: RAGAS judge LLM MUST be documented and held constant across both conditions. The judge is the **Ollama provider via `ChatOllama(model="minimax-m3:cloud", temperature=0.0, seed=42)`**, authenticated with `OLLAMA_API_KEY` (distinct from the Groq generator). Temperature=0 and fixed seed ensure deterministic scoring for re-scoring on saved outputs.
- **NFR-004**: Evaluation scripts MUST save raw per-question outputs before scoring, enabling re-scoring without re-running the expensive LLM pipeline.
- **NFR-005**: Target dataset size: **100 questions** by default (configurable), with a hard floor of 50 for valid paired testing.
- **NFR-006**: Category distribution SHOULD be stratified across all SVM-trained categories, with intentional inclusion of ambiguous/boundary questions.
- **NFR-007**: Statistical significance threshold α = 0.05 (configurable); effect size MUST be reported alongside p-values.

---

## Key Entities *(include if feature involves data)*

- **Evaluation Question**: A single test item containing `id`, `question` (text), `true_category` (ground-truth label), `reference_answer` (ground-truth answer text), `reference_contexts` (list of source chunk texts with `clean.csv` row IDs).
- **Pipeline Output (per condition)**: `question_id`, `predicted_category` (Condition A only), `retrieved_contexts` (list of chunks with metadata), `generated_answer` (text).
- **RAGAS Score Record**: `question_id`, `condition` (A|B), `context_precision`, `context_recall`, `faithfulness`, `answer_relevancy`, `answer_correctness`.
- **Statistical Result**: `metric_name`, `condition_A_mean`, `condition_B_mean`, `mean_delta`, `p_value`, `effect_size`, `significant` (bool), `test_used` (t-test|Wilcoxon).
- **Frozen Dataset**: Versioned JSONL file (`ticket_eval_v1.jsonl`) serving as the single source of truth for all evaluation runs.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Frozen evaluation dataset created with ≥50 questions covering all SVM categories, 100% traceable to `clean.csv`.
- **SC-002**: Both pipeline conditions execute successfully on 100% of dataset questions, producing retrievable outputs.
- **SC-003**: RAGAS scoring completes for all questions in both conditions with no missing metric values.
- **SC-004**: Statistical tests produce p-values and effect sizes for all 4–5 metrics, with multiple-comparisons correction applied.
- **SC-005**: Final report answers the primary hypothesis ("Does the classifier improve retrieval/answer quality?") with a clear yes/no/inconclusive verdict supported by effect sizes.

---

## SVM Category Reference

The SVM classifier was trained on the following categories (from `clean.csv`):

| Category Label | Description | Sample Count |
|----------------|-------------|--------------|
| billing | Billing and payment inquiries | ~ |
| technical | Technical support issues | ~ |
| account | Account management | ~ |
| general | General inquiries | ~ |
| ... | ... | ~ |

*Exact labels and counts to be populated from `backend/app/classifier/` training metadata or `clean.csv` analysis.*

---

## Assumptions

- The existing `backend/data/clean.csv`, Pinecone index, and `rag_artifacts/bm25_by_type.pkl` (with `__all__` index) are already present and valid.
- The SVM classifier (`app/classifier/svm_model.pkl`, `tfidf.pkl`) is already trained and functional.
- RAGAS is available and compatible with the project's Python environment.
- The Groq Llama 3.3 70B model and Cohere reranker are accessible via existing API keys in `backend/.env`.
- A suitable RAGAS judge LLM (different from the generator) is configured via Ollama: `ChatOllama(model="minimax-m3:cloud")` authenticated with `OLLAMA_API_KEY`.
- The `backend/evaluation/` directory structure exists (currently contains empty stubs).

---

## Edge Cases

- **Ambiguous questions**: Questions that genuinely span multiple categories — included to test classifier robustness.
- **Classifier misclassification**: Secondary analysis slices results by whether `predicted_category == true_category`.
- **Empty retrieval**: If a condition retrieves zero contexts for a question, RAGAS metrics should handle gracefully (score = 0 or NaN, documented).
- **API rate limits**: Evaluation script should batch requests or add delays to avoid hitting Groq/Cohere rate limits during the 2×N runs.
- **Non-deterministic LLM outputs**: Raw outputs are saved before scoring; re-running scoring on saved outputs must produce identical metric values.

---

## Open Questions *(resolved during clarification unless noted)*

| # | Question | Status | Resolution |
|---|----------|--------|------------|
| 1 | Dataset creation method | **Resolved** | Hybrid (RAGAS TestsetGenerator synthetic + human review). See FR-001. |
| 2 | Target N (dataset size) | **Resolved** | 100 questions (configurable, ≥50 floor). See NFR-005. |
| 3 | RAGAS judge LLM | **Resolved** | Ollama `ChatOllama(model="minimax-m3:cloud")` via `OLLAMA_API_KEY`, distinct from Groq generator. See NFR-003. |
| 4 | Include `answer_correctness` metric? | **Resolved** | Yes — enabled, justified by high-trust hybrid references. See FR-004. |
| 5 | Multiple-comparisons correction | **Resolved** | Benjamini-Hochberg (FDR). See FR-005. |
| 6 | Category-stratified reporting | **Deferred to planning** | Options: A) Yes (break down by each SVM category); B) No (only correct/incorrect slice). Depends on per-category N at planning time. |

---