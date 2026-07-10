# Implementation Plan: 001-rag-evaluation

**Branch**: `001-rag-evaluation` | **Date**: 2026-07-10 | **Spec**: specs/001-rag-evaluation/spec.md

**Input**: Feature specification from `specs/001-rag-evaluation/spec.md`

## Summary

Build a RAG evaluation framework to measure whether the SVM classifier improves retrieval/answer quality. The framework: (1) creates a frozen, versioned 100-question evaluation dataset via hybrid synthetic+human-review from `clean.csv`; (2) runs the full RAG pipeline under two conditions — Condition A (with classifier: SVM → Pinecone category filter → per-category BM25) and Condition B (without classifier: no filter → `__all__` BM25); (3) scores both with RAGAS (context_precision, context_recall, faithfulness, answer_relevancy, answer_correctness) using an Ollama judge (`ChatOllama(model="minimax-m3:cloud")`); (4) runs paired statistical tests (t-test/Wilcoxon) with Benjamini-Hochberg FDR correction; (5) generates a decision report at `backend/evaluation/results/report.md`.

## Technical Context

**Language/Version**: Python 3.11

**Primary Dependencies**: FastAPI, SQLAlchemy async, PostgreSQL, Pinecone, Groq, Cohere, Ollama (qwen3-embedding:0.6b), ragas, scikit-learn, numpy, pandas, scipy, statsmodels

**Storage**: PostgreSQL (tickets, queries), Pinecone (vector index), local `rag_artifacts/` (BM25 pickles), `backend/evaluation/dataset/` (JSONL), `backend/evaluation/results/` (outputs)

**Testing**: Manual verification via evaluation script runs; no automated test framework configured (known gap per AGENTS.md)

**Target Platform**: Linux server (backend), browser (frontend unchanged)

**Project Type**: Web-service (evaluation scripts added to existing backend)

**Performance Goals**: Complete 2×100 pipeline runs + scoring + stats in <30 minutes; API cost <$50 per full evaluation

**Constraints**: 
- Existing `/support/submit` endpoint behavior unchanged (default `use_category_filter=True`)
- RAGAS judge must differ from generator (Groq Llama 3.3 70B) — use Ollama `minimax-m3:cloud` with `temperature=0.0, seed=42`
- Frozen dataset identical for both conditions
- All pipeline components except classifier filter identical between conditions
- Structured logging on evaluation paths

**Scale/Scope**: 100 questions × 2 conditions = 200 pipeline executions; 5 RAGAS metrics × 100 questions × 2 conditions = 1000 metric scores

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate Criteria | Status |
|-----------|---------------|--------|
| I. Product-First Design | No DESIGN.md ban violations (purple gradients, shadows >8px, radii >16px, gradient text, glassmorphism, sketchy SVG, uppercase kickers, translateY hovers, bounce easing) | ☑ Pass |
| I. Product-First Design | All frontend colors use OKLCH tokens from `tokens.css` — no raw hex/rgb/named colors | ☑ Pass (no frontend changes) |
| I. Product-First Design | Primary action uses `--primary` only; accent (`--accent`) for links/info only | ☑ Pass (no frontend changes) |
| II. RAG Pipeline Integrity | Pipeline stages (classify → retrieve → rerank → generate) preserved; no stage removed without evaluation plan | ☑ Pass (evaluation isolates classifier only) |
| II. RAG Pipeline Integrity | Per-category BM25 routing preserved | ☑ Pass (Condition A uses it; Condition B uses `__all__` intentionally) |
| III. Accessibility Floor | Body text contrast ≥ 4.5:1; large text ≥ 3:1 on all surfaces | ☑ Pass (no frontend changes) |
| III. Accessibility Floor | Focus rings visible on all interactive elements (2px, 2-3px offset, never removed) | ☑ Pass (no frontend changes) |
| III. Accessibility Floor | `prefers-reduced-motion` honored — all transitions/animations reduce to 100ms crossfade or instant | ☑ Pass (no frontend changes) |
| III. Accessibility Floor | Touch targets ≥ 44×44px | ☑ Pass (no frontend changes) |
| III. Accessibility Floor | Programmatic labels on all fields; errors via `aria-describedby`; live region for form status | ☑ Pass (no frontend changes) |
| III. Accessibility Floor | Correct input types (`email`, `tel`) for mobile keyboards | ☑ Pass (no frontend changes) |
| IV. Restrained Technical Stack | No new external services without migration plan + cost/latency analysis | ☑ Pass (Ollama already in stack) |
| IV. Restrained Technical Stack | No new frontend runtime deps without bundle-size review | ☑ Pass (no frontend changes) |
| V. Observability & Reliability | Structured logging (request ID, latency, error class) on all backend paths | ☐ Needs implementation |
| V. Observability & Reliability | `/health` checks DB + Pinecone reachability | ☑ Pass (existing) |
| V. Observability & Reliability | CORS locked to `localhost:3000` / `127.0.0.1:3000` — no wildcards | ☑ Pass (existing) |
| V. Observability & Reliability | No silent failures — all API errors return structured `detail` | ☑ Pass (existing) |

**Overall Constitution Check**: ☑ PASS — proceed to Phase 0

## Configuration Strategy

All "configurable" parameters use **CLI flags with environment variable fallbacks**:

| Parameter | CLI Flag | Env Var | Default | Scope |
|-----------|----------|---------|---------|-------|
| Dataset size (N) | `--n` | `EVAL_DATASET_SIZE` | 100 | dataset creation only |
| Dataset floor | `--min-n` | `EVAL_DATASET_FLOOR` | 50 | dataset creation only |
| Random seed | `--seed` | `EVAL_SEED` | 42 | dataset, runner |
| Rate limit delay | `--delay` | `EVAL_DELAY_SEC` | 0.5 | runner |
| Batch size | `--batch-size` | `EVAL_BATCH_SIZE` | 10 | runner |
| Significance α | `--alpha` | `EVAL_ALPHA` | 0.05 | stats |
| Correction method | `--correction` | `EVAL_CORRECTION` | benjamini-hochberg | stats |
| Judge model | `--judge` | `EVAL_JUDGE_MODEL` | ollama:minimax-m3:cloud | scorer |
| Judge temperature | `--judge-temp` | `EVAL_JUDGE_TEMP` | 0.0 | scorer |
| Judge seed | `--judge-seed` | `EVAL_JUDGE_SEED` | 42 | scorer |

Priority: CLI flag > Env var > Default. Documented in each module's `--help`.

## Project Structure

### Documentation (this feature)

```text
specs/001-rag-evaluation/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── core/
│   │   └── pipeline.py          # Core RAG pipeline (modify to accept use_category_filter)
│   ├── rag/
│   │   ├── retriever.py         # Hybrid retriever (modify to support __all__ BM25)
│   │   └── generator.py         # LLM generator
│   ├── classifier/              # SVM + TF-IDF (existing)
│   ├── api/
│   │   └── routes.py            # /support/submit (unchanged default behavior)
│   └── evaluation/              # NEW: evaluation framework
│       ├── __init__.py
│       ├── dataset.py           # Dataset creation (RAGAS TestsetGenerator + human review)
│       ├── runner.py            # Dual-condition pipeline execution
│       ├── scorer.py            # RAGAS scoring with Ollama judge
│       ├── stats.py             # Paired statistical tests + BH correction
│       ├── report.py            # Final report generation
│       └── main.py              # CLI entry point
├── evaluation/
│   ├── dataset/
│   │   └── ticket_eval_v1.jsonl # Frozen evaluation dataset (generated dataset
│   └── results/
│       ├── condition_a_outputs.jsonl
│       ├── condition_b_outputs.jsonl
│       ├── ragas_scores.csv
│       ├── statistical_results.json
│       └── report.md
├── data/
│   └── clean.csv                # Knowledge base (existing)
├── rag_artifacts/
│   ├── knowledge_corpus.pkl     # BM25 corpus (existing)
│   └── bm25_by_type.pkl         # Per-category + __all__ BM25 indices (existing)
├── scripts/
│   └── ingest_knowledge.py      # Knowledge ingestion (existing)
└── requirements.txt             # Add ragas, scipy, statsmodels, langchain-ollama, scikit-learn, numpy, pandas
```

**Structure Decision**: Extends existing backend monorepo with new `backend/app/evaluation/` module and `backend/evaluation/` data directories. No frontend changes.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New `ragas` dependency | Required for standardized RAG evaluation metrics; no equivalent in existing stack | Manual metric implementation would be error-prone and non-standard |
| New `scipy`/`statsmodels` dependencies | Required for paired t-test, Wilcoxon, Benjamini-Hochberg correction | Custom stats implementation lacks peer review and increases maintenance |
| Ollama judge model (`minimax-m3:cloud`) | Must differ from Groq generator to avoid self-grading bias; Ollama already in infra | Adding OpenAI/GPT-4o would require new API key, cost, and external dependency |

## Phase 0: Research

All clarifications resolved in spec. Research tasks:

1. **RAGAS TestsetGenerator usage** — Best practices for generating evaluation datasets from CSV knowledge bases with traceable row IDs
2. **Ollama `ChatOllama` integration with RAGAS** — Configuring a custom judge LLM via LangChain's `ChatOllama` for RAGAS metrics
3. **Paired statistical test selection** — When to use t-test vs. Wilcoxon for RAGAS metric deltas; Benjamini-Hochberg implementation with `statsmodels`
4. **Dual-condition pipeline isolation** — Patterns for running identical pipeline with single boolean flag controlling classifier filter
5. **Frozen dataset versioning** — Ensuring `ticket_eval_v1.jsonl` immutability across runs

## Phase 1: Design & Contracts

### data-model.md

Entities from spec:
- **EvaluationQuestion**: id, question, true_category, reference_answer, reference_contexts[{text, clean_csv_row_id}]
- **PipelineOutput**: question_id, condition (A|B), predicted_category (A only), retrieved_contexts[{text, metadata}], generated_answer
- **RAGASScore**: question_id, condition, context_precision, context_recall, faithfulness, answer_relevancy, answer_correctness
- **StatisticalResult**: metric_name, condition_A_mean, condition_B_mean, mean_delta, p_value, effect_size, significant, test_used
- **FrozenDataset**: version, created_at, questions[EvaluationQuestion]

### contracts/

No external API contracts — evaluation is internal CLI/batch. Internal module interfaces:
- `dataset.create_dataset(clean_csv_path, n=100, output_path) -> path`
- `runner.run_conditions(dataset_path, use_category_filter=True/False) -> outputs_path`
- `scorer.score(outputs_path, judge_llm) -> scores_path`
- `stats.analyze(scores_path, correction='benjamini-hochberg') -> results_path`
- `report.generate(results_path, scores_path, dataset_path) -> report_path`

### quickstart.md

Run evaluation end-to-end:
```bash
cd backend
# 1. Create dataset (one-time, human review required)
python -m app.evaluation.dataset --n 100 --output evaluation/dataset/ticket_eval_v1.jsonl
# 2. Run both conditions
python -m app.evaluation.runner --dataset evaluation/dataset/ticket_eval_v1.jsonl --condition A --output evaluation/results/condition_a_outputs.jsonl
python -m app.evaluation.runner --dataset evaluation/dataset/ticket_eval_v1.jsonl --condition B --output evaluation/results/condition_b_outputs.jsonl
# 3. Score with RAGAS
python -m app.evaluation.scorer --outputs evaluation/results/condition_a_outputs.jsonl evaluation/results/condition_b_outputs.jsonl --judge "ollama:minimax-m3:cloud" --output evaluation/results/ragas_scores.csv
# 4. Statistical analysis
python -m app.evaluation.stats --scores evaluation/results/ragas_scores.csv --correction benjamini-hochberg --output evaluation/results/statistical_results.json
# 5. Generate report
python -m app.evaluation.report --results evaluation/results/statistical_results.json --scores evaluation/results/ragas_scores.csv --dataset evaluation/dataset/ticket_eval_v1.jsonl --output evaluation/results/report.md
```

## Phase 2: Task Generation

Run `/speckit.tasks` to generate `tasks.md` with concrete implementation steps.

---
*Plan generated by /speckit.plan*