# Quickstart: RAG Evaluation Framework

Run the full evaluation end-to-end from a fresh backend environment.

## Prerequisites

```powershell
# 1. Ensure backend services running
# PostgreSQL, Ollama (qwen3-embedding:0.6b + minimax-m3:cloud), Pinecone index, .env keys

# 2. Activate venv
cd backend
.\venv\Scripts\activate

# 3. Install evaluation dependencies
pip install ragas scipy statsmodels langchain-ollama
```

## Step 1: Create Frozen Dataset (one-time, human review required)

```powershell
python -m app.evaluation.dataset `
    --clean-csv ../data/clean.csv `
    --n 100 `
    --output ../evaluation/dataset/ticket_eval_v1.jsonl `
    --metadata ../evaluation/dataset/metadata.json
```
- Generates ~150 candidates via RAGAS TestsetGenerator
- Opens interactive review: confirm `reference_answer`, `true_category`, select `reference_contexts` (trace to clean.csv row IDs)
- Outputs frozen `ticket_eval_v1.jsonl` + `metadata.json` (SHA256, version, category distribution)

## Step 2: Run Both Pipeline Conditions

```powershell
# Condition A: WITH classifier (default production behavior)
python -m app.evaluation.runner `
    --dataset ../evaluation/dataset/ticket_eval_v1.jsonl `
    --condition A `
    --output ../evaluation/results/condition_a_outputs.jsonl `
    --delay 0.5

# Condition B: WITHOUT classifier
python -m app.evaluation.runner `
    --dataset ../evaluation/dataset/ticket_eval_v1.jsonl `
    --condition B `
    --output ../evaluation/results/condition_b_outputs.jsonl `
    --delay 0.5
```
- Each run: 100 questions × full pipeline (embed → retrieve → rerank → generate)
- `--delay` respects Groq/Cohere rate limits
- Outputs: `PipelineOutput` JSONL with `predicted_category` (A only), `retrieved_contexts`, `generated_answer`

## Step 3: Score with RAGAS

```powershell
python -m app.evaluation.scorer `
    --outputs ../evaluation/results/condition_a_outputs.jsonl ../evaluation/results/condition_b_outputs.jsonl `
    --judge "ollama:minimax-m3:cloud" `
    --metrics context_precision context_recall faithfulness answer_relevancy answer_correctness `
    --output ../evaluation/results/ragas_scores.csv
```
- Uses `ChatOllama(model="minimax-m3:cloud")` via `OLLAMA_API_KEY`
- Computes all 5 metrics for both conditions
- Output: CSV with columns `question_id,condition,context_precision,context_recall,faithfulness,answer_relevancy,answer_correctness`

## Step 4: Statistical Analysis

```powershell
python -m app.evaluation.stats `
    --scores ../evaluation/results/ragas_scores.csv `
    --correction benjamini-hochberg `
    --alpha 0.05 `
    --output ../evaluation/results/statistical_results.json
```
- Paired deltas per question → Shapiro-Wilk → t-test or Wilcoxon
- BH FDR correction across 5 metrics
- Output: `StatisticalResult` array with p-values, effect sizes, significance verdicts

## Step 5: Generate Report

```powershell
python -m app.evaluation.report `
    --results ../evaluation/results/statistical_results.json `
    --scores ../evaluation/results/ragas_scores.csv `
    --dataset ../evaluation/dataset/ticket_eval_v1.jsonl `
    --output ../evaluation/results/report.md
```
- Produces `report.md` with: dataset summary, metric tables, statistical outcomes, correct/incorrect slice, plain-language conclusion

## Verify Outputs

```powershell
cat ../evaluation/results/report.md
```

Expected conclusion format:
> **Conclusion**: The SVM classifier [does/does not] significantly improve retrieval/answer quality (context_precision: p=0.XX, d=X.XX; ...). Effect sizes are [small/medium/large]. Recommendation: [keep/remove] the category filter in production.

## One-Liner (after dataset exists)

```powershell
# Run all steps sequentially (dataset must exist)
python -m app.evaluation.main --all --dataset ../evaluation/dataset/ticket_eval_v1.jsonl --judge ollama:minimax-m3:cloud
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Ollama connection error | Ensure `OLLAMA_API_KEY` set; `ollama serve` running; model `minimax-m3:cloud` pulled |
| Groq rate limit | Increase `--delay` to 1.0–2.0s; use smaller batch |
| Empty retrieval → NaN scores | Report shows NaN; check Pinecone index and BM25 artifacts |
| Dataset hash mismatch | Re-run Step 1; do not edit frozen JSONL manually |
| Wilcoxon "zero variance" | All deltas identical; report as "no difference" |

## File Layout After Run

```
backend/evaluation/
├── dataset/
│   ├── ticket_eval_v1.jsonl       # Frozen 100 questions
│   └── metadata.json              # Version, hash, distribution
└── results/
    ├── condition_a_outputs.jsonl  # 100 PipelineOutput (with classifier)
    ├── condition_b_outputs.jsonl  # 100 PipelineOutput (without)
    ├── ragas_scores.csv           # 200 rows × 5 metrics
    ├── statistical_results.json   # 5 StatisticalResult objects
    └── report.md                  # Human-readable conclusion
```