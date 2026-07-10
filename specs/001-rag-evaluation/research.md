# Research: RAG Evaluation Framework

## Decisions & Rationale

### 1. Dataset Creation: Hybrid Synthetic + Human Review
**Decision**: Use RAGAS `TestsetGenerator` to synthesize candidate questions from `clean.csv`, then human review curates 100 questions with verified reference answers and `clean.csv` row-ID traceability.

**Rationale**: 
- Pure synthetic (Option A) is fast but produces noisy reference answers unsuitable for `answer_correctness`
- Pure manual (Option B) yields high-trust data but caps N at ~30-50 in reasonable time
- Hybrid (Option C) gives volume (100+) with quality: generator proposes diverse candidates including boundary cases; reviewer validates/edits answers and confirms source chunks

**Alternatives Considered**:
- Pure RAGAS generator with no review → rejected (reference quality too low for `answer_correctness`)
- Crowdsourced annotation → rejected (cost, coordination, no domain expertise)

### 2. Target N = 100 Questions
**Decision**: Default dataset size = 100 questions (configurable, floor = 50).

**Rationale**:
- Paired tests need N≥30 for CLT; N=100 gives solid power for small-to-medium effects (d=0.3-0.5) across 5 metrics
- 200 pipeline runs (100 × 2 conditions) ≈ 20-30 min at ~6-8 sec/run; cost ~$15-25 on Groq/Cohere
- N=150+ yields diminishing returns; N=50 underpowered for 5-metric correction

**Alternatives Considered**:
- N=50 → rejected (borderline power, especially after BH correction)
- N=200 → rejected (2× cost/time, marginal power gain)

### 3. RAGAS Judge: Ollama `minimax-m3:cloud` via `ChatOllama`
**Decision**: Use hosted Ollama model `minimax-m3:cloud` authenticated with `OLLAMA_API_KEY`.

**Rationale**:
- Must differ from generator (Groq Llama 3.3 70B) to avoid self-grading bias
- Ollama already in stack for embeddings (`qwen3-embedding:0.6b`); no new infrastructure
- `minimax-m3:cloud` is a strong instruction-tuned model suitable for evaluation
- Hosted Ollama avoids local GPU requirements; `OLLAMA_API_KEY` in `.env` enables auth

**Alternatives Considered**:
- GPT-4o (OpenAI) → strongest judge but new vendor, cost, latency; requires new API key
- Local Llama 3.1 70B via Ollama → needs GPU VRAM not guaranteed in deployment
- Same Groq model → rejected (constitutional ban on self-grading)

### 4. Include `answer_correctness` Metric
**Decision**: Enable `answer_correctness` as 5th RAGAS metric.

**Rationale**: 
- Hybrid dataset yields high-trust `reference_answer` (human-verified)
- `answer_correctness` directly measures answer accuracy vs. reference — the ultimate product quality signal
- Complements `faithfulness` (hallucination) and `answer_relevancy` (relevance)

**Alternatives Considered**:
- Stick to 4 core metrics → rejected (misses direct correctness signal; hybrid data makes it viable)

### 5. Multiple-Comparisons: Benjamini-Hochberg (FDR)
**Decision**: Benjamini-Hochberg procedure at α=0.05 across 5 metrics.

**Rationale**:
- RAGAS metrics are correlated (context_precision ↔ recall, faithfulness ↔ correctness)
- Bonferroni assumes independence → overly conservative (FWER control)
- BH controls False Discovery Rate → standard for correlated scientific metrics
- More power to detect true classifier effects while limiting false positives

**Alternatives Considered**:
- Bonferroni → rejected (conservative; may miss real effects)
- Holm-Bonferroni → rejected (step-down FWER, still conservative for correlated tests)
- No correction → rejected (inflated Type I error across 5 tests)

### 6. Dual-Condition Pipeline Execution
**Decision**: Single `use_category_filter` boolean in retriever controls both conditions:
- `True` (default, Condition A): SVM → Pinecone metadata filter → per-category BM25
- `False` (Condition B): Skip SVM → no Pinecone filter → `__all__` BM25

**Rationale**:
- Isolates classifier effect; all other components (embeddings, reranker, LLM, prompt, top-k, temperature, seed) identical
- Minimal code change: retriever accepts flag; pipeline passes it through
- Production endpoint unchanged (default `True`)

**Alternatives Considered**:
- Two separate pipeline code paths → rejected (drift risk, maintenance burden)
- Separate retriever instances → rejected (same isolation, more config)

### 7. Statistical Test Selection: Shapiro-Wilk → t-test/Wilcoxon
**Decision**: For each metric, test delta normality (Shapiro-Wilk); if p>0.05 use paired t-test, else Wilcoxon signed-rank.

**Rationale**:
- t-test more powerful when normality holds
- Wilcoxon robust to non-normality (common with bounded [0,1] metrics)
- Automated selection avoids manual per-metric decisions

**Alternatives Considered**:
- Always Wilcoxon → rejected (loses power when normal)
- Always t-test → rejected (invalid if non-normal)
- Bootstrap CI → rejected (more complex, less standard for paired comparison)

### 8. Secondary Slice: Correct vs. Incorrect Classifier
**Decision**: Partition Condition A questions by `predicted_category == true_category`; report stats per slice.

**Rationale**:
- Sanity check: classifier should help most when correct, may hurt when wrong
- Explains aggregate null result (e.g., correct slice improves, incorrect degrades, net zero)
- Low overhead: single extra groupby in stats module

**Alternatives Considered**:
- Per-category breakdown → deferred (requires N≈20/category; 100 questions → ~5-8 categories → N≈12-20 each, underpowered)
- No secondary analysis → rejected (misses diagnostic insight)

## Best Practices Adopted

| Area | Practice | Source |
|------|----------|--------|
| RAGAS evaluation | Separate judge LLM from generator | RAGAS docs, "Evaluating RAG" literature |
| Statistical rigor | Paired design, normality check, effect sizes, FDR correction | "Statistical Rigor in ML Evaluation" (NeurIPS 2023) |
| Dataset versioning | Frozen JSONL + SHA-256 metadata | ML reproducibility standards |
| Pipeline isolation | Single flag toggle, identical seeds/components | Causal inference in IR |
| Reporting | Effect sizes + plain-language conclusion | ASA p-value statement, FDA guidance |

## Open Research Items (Deferred to Planning)

1. **Category-stratified reporting** (Open Question #6): Requires per-category N. Decision at planning based on observed category distribution in dataset.

2. **RAGAS version pinning**: `ragas==0.2.6` used; verify compatibility with LangChain 0.1+ and Ollama integration.

3. **Ollama hosted vs. local auth**: Confirm `ChatOllama` accepts `api_key` param or requires `base_url` with token in header. Test before implementation.

4. **Groq rate limits during 200 runs**: Empirical test needed; may require `--delay-seconds` or batch async with semaphore.

5. **Empty retrieval handling**: RAGAS returns NaN for context_precision/recall when retrieved_contexts empty. Document as 0 or NaN in report.

## References

- RAGAS paper: "RAGAS: Automated Evaluation of Retrieval Augmented Generation" (2023)
- Benjamini & Hochberg (1995): "Controlling the False Discovery Rate"
- Cohen (1988): "Statistical Power Analysis for the Behavioral Sciences" (effect size thresholds)
- ASA Statement on p-values (2016)