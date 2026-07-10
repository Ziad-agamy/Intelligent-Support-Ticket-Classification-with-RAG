# Internal Module Contracts

These define the Python interfaces between evaluation pipeline stages. No external HTTP APIs.

## Dataset Module (`app.evaluation.dataset`)

```python
def create_dataset(
    clean_csv_path: str,
    n_questions: int = 100,
    output_path: str = "evaluation/dataset/ticket_eval_v1.jsonl",
    metadata_path: str = "evaluation/dataset/metadata.json",
    *,
    categories: list[str] | None = None,
    seed: int = 42,
) -> tuple[str, str]:
    """
    Generate evaluation dataset via RAGAS TestsetGenerator + human review hook.
    
    Steps:
    1. Load clean.csv as LangChain Documents with metadata (row_id, category)
    2. Run TestsetGenerator to produce n_questions * 1.5 candidates
    3. Human review: present candidates, collect reference_answer, confirm true_category, select reference_contexts
    4. Write JSONL (one EvaluationQuestion per line) and metadata.json with SHA256 hash
    
    Returns: (dataset_jsonl_path, metadata_json_path)
    """
    ...

def load_dataset(path: str) -> list[EvaluationQuestion]:
    """Load frozen dataset, verify SHA256 matches metadata.json"""
    ...

def verify_dataset_integrity(dataset_path: str, metadata_path: str) -> bool:
    """Verify file hash matches metadata; raise if mismatch"""
    ...
```

## Runner Module (`app.evaluation.runner`)

```python
def run_condition(
    dataset_path: str,
    condition: Literal["A", "B"],
    output_path: str,
    *,
    use_category_filter: bool | None = None,  # True=A, False=B; overrides condition if set
    pipeline: Pipeline | None = None,         # Shared pipeline for identical components
    batch_size: int = 10,
    delay_seconds: float = 0.5,               # Rate limit Groq/Cohere
) -> str:
    """
    Execute full RAG pipeline for all questions in dataset under one condition.
    
    Condition A (use_category_filter=True): 
      - SVM classify → Pinecone metadata filter → per-category BM25
    Condition B (use_category_filter=False):
      - Skip classifier → no Pinecone filter → __all__ BM25
    
    Captures per-question: predicted_category (A only), retrieved_contexts, generated_answer
    Writes PipelineOutput JSONL.
    
    Returns: output_path
    """
    ...

def run_both_conditions(
    dataset_path: str,
    output_dir: str = "evaluation/results/",
    pipeline: Pipeline | None = None,
) -> tuple[str, str]:
    """Convenience: run A then B with shared pipeline; returns (path_a, path_b)"""
    ...
```

## Scorer Module (`app.evaluation.scorer`)

```python
def score_outputs(
    condition_a_path: str,
    condition_b_path: str,
    dataset_path: str,
    judge_llm: BaseChatModel,          # e.g., ChatOllama(model="minimax-m3:cloud")
    output_path: str = "evaluation/results/ragas_scores.csv",
    metrics: list[str] = [
        "context_precision",
        "context_recall", 
        "faithfulness",
        "answer_relevancy",
        "answer_correctness",          # Enabled per clarification
    ],
) -> str:
    """
    Score both condition outputs with RAGAS using same judge LLM.
    
    Reads dataset for reference_answer + reference_contexts.
    Computes all metrics per question per condition.
    Writes CSV with columns: question_id, condition, <metrics...>
    
    Returns: output_path
    """
    ...
```

## Stats Module (`app.evaluation.stats`)

```python
def analyze_scores(
    scores_path: str,
    output_path: str = "evaluation/results/statistical_results.json",
    alpha: float = 0.05,
    correction: Literal["benjamini-hochberg", "bonferroni"] = "benjamini-hochberg",
) -> str:
    """
    Paired statistical analysis on per-question metric deltas (A - B).
    
    For each metric:
    1. Compute deltas = score_A - score_B per question
    2. Shapiro-Wilk on deltas → if p > 0.05 use paired t-test, else Wilcoxon
    3. Collect raw p-values across all metrics
    4. Apply Benjamini-Hochberg (FDR) correction
    5. Compute effect size: Cohen's d (t-test) or rank-biserial (Wilcoxon)
    6. Write StatisticalResult JSON array
    
    Also produces secondary slice: correct vs. incorrect classifier predictions (Condition A only)
    
    Returns: output_path
    """
    ...
```

## Report Module (`app.evaluation.report`)

```python
def generate_report(
    stats_path: str,
    scores_path: str,
    dataset_path: str,
    output_path: str = "evaluation/results/report.md",
) -> str:
    """
    Generate human-readable markdown report.
    
    Sections:
    1. Dataset Summary (size, category distribution, hash)
    2. Per-Condition Metric Tables (mean ± std per metric)
    3. Statistical Results (p-values, effect sizes, significance after correction)
    4. Secondary Slice: Correct vs Incorrect Classifier Predictions
    5. Plain-Language Conclusion (one paragraph: "The classifier [improves/does not improve/harms] retrieval and answer quality. Effect sizes are [small/medium/large]. Recommendation: [keep/remove] the classifier.")
    
    Returns: output_path
    """
    ...
```