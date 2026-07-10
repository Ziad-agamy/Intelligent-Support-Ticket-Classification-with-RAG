# Evaluation Plan: RAG Retrieval Quality With vs. Without SVM Category Classifier

## 1. Background

The customer support ticket system currently classifies each incoming question into a
category using a pre-trained SVM + TF-IDF classifier (`app/classifier/model.py`,
`svm_model.pkl`, `tfidf.pkl`). The predicted category is then used to filter the
retrieval space before running the hybrid retriever:

- **Pinecone** vector search (weight 0.7), scoped to the predicted category (via
  metadata filter) instead of the full index.
- **BM25** keyword search (weight 0.3), using a **per-category** BM25 index
  (`rag_artifacts/bm25_by_type.pkl`) instead of the `__all__` corpus.
- Results are merged and passed through a **Cohere reranker**, then into the
  **Groq Llama 3.3 70B** generator.

The hypothesis to test: **does classifier-based category filtering measurably improve
retrieval and answer quality, compared to searching the entire knowledge base
unfiltered?**

This is framed as a hypothesis test, not a general-purpose benchmark. The deliverable
is a statistically grounded yes/no answer (with effect size), not a leaderboard.

## 2. Goal

Run the existing RAG pipeline twice over the same set of evaluation questions:

- **Condition A ("With Classifier")** — current production behavior. SVM predicts a
  category; Pinecone query uses a metadata filter for that category; BM25 uses the
  per-category index for that category.
- **Condition B ("Without Classifier")** — classifier is bypassed entirely. Pinecone
  query runs against the full index with no metadata filter; BM25 uses the `__all__`
  (unfiltered) index.

Everything else in the pipeline (embeddings, reranker, LLM, prompt, top-k, generation
parameters, temperature, seed if available) must be held identical between the two
conditions. The classifier's presence/absence is the only independent variable.

Score both conditions with the full RAGAS metric suite, then run a statistical
hypothesis test on the paired per-question metric deltas to determine whether the
observed difference (if any) is statistically significant or within noise.

## 3. Non-Goals

- Not evaluating the SVM classifier's own accuracy (precision/recall on category
  labels) — only its **downstream effect** on retrieval/generation quality.
- Not tuning hyperparameters (Pinecone/BM25 weights, top-k, reranker top-n) — both
  conditions must reuse whatever the current pipeline defaults are.
- Not evaluating latency/cost, only quality metrics (may be captured as a secondary
  observation, not the primary hypothesis).
- Not building a new UI or persisting evaluation results to PostgreSQL — outputs are
  files (CSV/JSON/report), not new production tables.
- No changes to the production `/support/submit` endpoint behavior.

## 4. Ground Truth Dataset — Open Question, Needs a Decision

We do not yet have a labeled evaluation set. This plan must produce one before
metrics can be computed, since most RAGAS metrics (context precision, context recall,
answer correctness) require ground truth (`reference` answer and/or `reference`
context), not just generated output.

The spec produced from this plan should treat dataset creation as its own explicit
task/phase, with the following decisions required from the user during
`/speckit.specify` → `/speckit.plan` clarification (or resolved by an agent per the
options below):

**Option 1 — Synthetic generation from `backend/data/clean.csv`.**
Use an LLM (e.g. the same Groq model, or a stronger model reserved only for dataset
authoring — never the model under test, to avoid self-grading bias) to generate
question/ground-truth-answer/ground-truth-context triples directly from the cleaned
knowledge base rows. RAGAS ships a `TestsetGenerator` for exactly this. Each row of
`clean.csv` (or a stratified sample across categories) becomes one or more QA pairs.

**Option 2 — Manual/curated set.**
Hand-write or hand-review a smaller set (e.g. 30–50 questions) with the domain owner
supplying the correct answer and which knowledge base chunk(s) it should come from.
Higher trust, much smaller N, more labor.

**Option 3 — Hybrid.**
Synthetic generation for volume, human spot-check/correction pass for quality, before
freezing the set.

**Required properties of the final dataset regardless of option chosen:**
- Every question must be labeled with its **true category** (the category the
  question-generation process used, independent of what the SVM predicts) so we can
  later slice results by "classifier predicted correctly" vs. "classifier predicted
  incorrectly" as a secondary analysis.
- Every question must have a `reference` (ground truth) answer.
- Every question must have `reference_contexts` — the actual source chunk(s) it was
  derived from, traceable back to `clean.csv` row IDs — so `context_precision` and
  `context_recall` are computable.
- Category distribution should be stratified to roughly match (or deliberately cover)
  every category the SVM classifier was trained on, including edge cases likely to be
  **misclassified** (ambiguous, multi-topic, or boundary questions) — these are the
  cases most likely to reveal a real difference between conditions.
- Target size: minimum ~50 questions for a first pass; ideally 100+ for the paired
  statistical test to have reasonable power. The spec should treat this number as
  configurable, not hardcoded.
- Dataset is frozen (versioned, e.g. `eval/dataset/ticket_eval_v1.jsonl`) before either
  condition is run, and the same frozen file is used for both conditions.

## 5. System Under Test — Two Retrieval Modes

Both conditions must reuse the existing `app/rag/retriever.py` and
`app/rag/generator.py` code paths as much as possible, to avoid the evaluation testing
a different system than production. The recommended approach is to add a single
boolean/flag parameter (e.g. `use_category_filter: bool`) threaded through the
retriever entrypoint, rather than duplicating retriever logic:

- `use_category_filter=True` (Condition A): behavior unchanged from current
  production code — classify, then filter Pinecone by metadata and select the
  per-category BM25 retriever.
- `use_category_filter=False` (Condition B): skip the SVM classifier call entirely,
  query Pinecone with no metadata filter, and use the `__all__` BM25 retriever.

This flag-based approach (vs. two separate scripts) is strongly preferred because it
guarantees both conditions share identical embedding calls, reranker calls, prompts,
and LLM calls — isolating the classifier as the only variable, which is the whole
point of the hypothesis test.

The spec should call out that `ingest_knowledge.py` / `rag_artifacts` must already
contain both the per-category BM25 indices and the `__all__` index (per the README,
`bm25_by_type.pkl` already stores both), so no re-ingestion should be required.

## 6. Evaluation Metrics (RAGAS — Full Suite)

Compute all four core RAGAS metrics, run independently per condition, per question:

| Metric | What it measures | Depends on |
|---|---|---|
| `context_precision` | Are retrieved chunks relevant / not noisy? | retrieved contexts + reference |
| `context_recall` | Did retrieval surface all needed ground-truth info? | retrieved contexts + reference_contexts |
| `faithfulness` | Is the generated answer grounded in retrieved context (no hallucination)? | generated answer + retrieved contexts |
| `answer_relevancy` | Does the generated answer actually address the question? | generated answer + question |

Optionally, if ground truth answers are high quality: `answer_correctness` (semantic +
factual comparison of generated vs. reference answer) as a fifth metric, since it's
the metric most directly tied to "did the user get a good answer."

The **primary metrics for this specific hypothesis** (classifier's effect) are
`context_precision` and `context_recall`, since the classifier can only affect what
gets retrieved — not how the LLM writes the final answer. `faithfulness` and
`answer_relevancy` are secondary/downstream — they matter for describing real-world
impact, but a null result there while `context_precision`/`recall` differ significantly
is a meaningful and expected finding, not a contradiction, and should be reported as
such rather than smoothed over.

The evaluator LLM used by RAGAS to score these metrics (RAGAS uses an LLM-as-judge
internally for several of them) should be documented explicitly and held constant
across both conditions — ideally a different/stronger model than the Groq generator
under test, to reduce judge bias.

## 7. Statistical Hypothesis Test

This is a **paired** comparison — the same question is run through both conditions —
so the design must use paired statistical tests, not independent-sample tests.

For each of the metrics in Section 6:

- **H0 (null hypothesis):** The mean metric score is the same with and without the
  classifier (classifier has no effect on retrieval/answer quality).
- **H1 (alternative hypothesis):** The mean metric score differs between conditions.

**Procedure:**
1. Compute per-question metric scores for Condition A and Condition B (same question
   ID appears in both, so scores are paired).
2. Compute per-question deltas: `delta_i = score_A_i - score_B_i`.
3. Check normality of deltas (e.g. Shapiro-Wilk) to choose the right test:
   - If deltas approximately normal → **paired t-test**.
   - If not → **Wilcoxon signed-rank test** (non-parametric paired test), which is
     likely the safer default given RAGAS scores are bounded [0,1] and often skewed.
4. Report p-value per metric against a pre-declared significance threshold
   (α = 0.05, configurable).
5. Report effect size alongside significance (e.g. mean delta, Cohen's d for the
   paired differences, or matched-pairs rank-biserial correlation for Wilcoxon) —
   statistical significance alone is not sufficient to claim practical relevance,
   especially since large N can make tiny deltas "significant."
6. Apply a multiple-comparisons correction (e.g. Bonferroni or Benjamini-Hochberg)
   since 4–5 metrics are being tested simultaneously on the same dataset, to control
   false-positive rate.

**Secondary slice (not part of the primary hypothesis test, but valuable):**
Break results out by whether the SVM classifier's predicted category matched the
question's true/labeled category (Section 4). The expectation is that any advantage
from Condition A should concentrate in correctly-classified questions and vanish or
reverse on misclassified ones — this is a useful sanity check on *why* any observed
effect exists.

## 8. Experiment Execution Plan

1. **Freeze the dataset** (Section 4) as a versioned file.
2. **Add the `use_category_filter` flag** to the retriever (Section 5) without
   changing default production behavior (default remains `True`).
3. **Build a standalone evaluation script/notebook** (e.g.
   `backend/evaluation/run_eval.py`, replacing the current empty
   `evaluation/evaluate.py` stub) that:
   - Loads the frozen dataset.
   - For each question, runs the full pipeline (classify-or-skip → retrieve → rerank
     → generate) under both conditions, capturing: predicted category (Condition A
     only), retrieved contexts (both), generated answer (both).
   - Saves raw per-question, per-condition outputs to disk (e.g. JSON/CSV) before
     scoring — so RAGAS scoring can be re-run independently without re-calling the LLM
     pipeline (expensive, non-deterministic if re-run).
4. **Score both result sets with RAGAS**, producing per-question, per-metric scores
   for both conditions.
5. **Run the statistical tests** (Section 7) on the paired scores.
6. **Generate a report** (markdown or notebook) summarizing:
   - Dataset composition (size, category distribution).
   - Per-metric mean/median/std for both conditions.
   - Per-metric p-value, effect size, and significance verdict.
   - The secondary correct-vs-incorrect-classification slice.
   - A plain-language conclusion: does the classifier help, hurt, or make no
     detectable difference, and how confident are we given N and effect size.

## 9. Deliverables

- `backend/evaluation/dataset/ticket_eval_v1.jsonl` — frozen ground truth eval set.
- `backend/evaluation/run_eval.py` (or notebook) — runs both conditions, saves raw
  outputs.
- `backend/evaluation/score_ragas.py` (or notebook) — scores raw outputs with RAGAS.
- `backend/evaluation/stats_test.py` (or notebook) — paired hypothesis test + effect
  size + report generation.
- `backend/evaluation/results/` — raw outputs, RAGAS scores (CSV/JSON), and final
  report (markdown) for both conditions.
- A short retriever code change: `use_category_filter` flag, default-on, isolated
  enough to not affect the production endpoint's current behavior.

## 10. Open Questions to Resolve During Spec/Plan Phase

- Which dataset-creation option (Section 4) will actually be used, and who reviews it
  for quality before freezing?
- Target N for the eval set, and whether category distribution should mirror the
  training data or be deliberately balanced/stress-tested.
- Which model serves as the RAGAS judge LLM, and whether its API cost/rate limits are
  acceptable for the chosen N × 2 conditions × ~4-5 metrics.
- Significance threshold (α) and multiple-comparisons correction method to use.
- Whether `answer_correctness` is included (requires higher-trust reference answers)
  or the suite is limited to the four reference-context-based metrics.
- Whether results should also be broken down by category (not just
  classifier-correct/incorrect) to see if the classifier's benefit, if any, is
  concentrated in specific categories.
