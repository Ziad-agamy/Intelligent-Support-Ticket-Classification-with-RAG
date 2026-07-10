# Data Model: RAG Evaluation Framework

## Entities

### EvaluationQuestion
**Source**: `evaluation/dataset/ticket_eval_v1.jsonl` (one JSON object per line)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string (UUID) | ✓ | Unique question identifier |
| `question` | string | ✓ | User-facing question text |
| `true_category` | string | ✓ | Ground-truth SVM category label (from training set) |
| `reference_answer` | string | ✓ | Human-verified gold answer |
| `reference_contexts` | array[ReferenceContext] | ✓ | Source chunks used to derive reference_answer |
| `is_ambiguous` | boolean | ✗ | True if question intentionally spans categories |
| `created_at` | ISO8601 datetime | ✓ | Dataset freeze timestamp |

#### ReferenceContext
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `text` | string | ✓ | Chunk text from knowledge base |
| `clean_csv_row_id` | integer | ✓ | Row index in `clean.csv` for traceability |
| `category` | string | ✗ | Category label of source chunk |

### PipelineOutput (per condition)
**Source**: `evaluation/results/condition_{a,b}_outputs.jsonl`

| Field | Type | Required | Condition | Description |
|-------|------|----------|-----------|-------------|
| `question_id` | string (UUID) | ✓ | A, B | Links to EvaluationQuestion |
| `predicted_category` | string | ✗ | A only | SVM classifier output |
| `retrieved_contexts` | array[RetrievedContext] | ✓ | A, B | Chunks returned by hybrid retriever |
| `generated_answer` | string | ✓ | A, B | LLM output after rerank + generate |
| `latency_ms` | integer | ✗ | A, B | End-to-end pipeline latency |
| `retrieval_params` | object | ✗ | A, B | `{use_category_filter: bool, pinecone_filter: dict, bm25_index: str}` |

#### RetrievedContext
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `text` | string | ✓ | Chunk text |
| `score` | float | ✓ | Combined Pinecone + BM25 score |
| `metadata` | object | ✓ | `{category, clean_csv_row_id, source}` |

### RAGASScoreRecord
**Source**: `evaluation/results/ragas_scores.csv`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `question_id` | string (UUID) | ✓ | Links to EvaluationQuestion |
| `condition` | enum("A", "B") | ✓ | Condition A (with classifier) or B (without) |
| `context_precision` | float | ✓ | RAGAS context precision [0,1] |
| `context_recall` | float | ✓ | RAGAS context recall [0,1] |
| `faithfulness` | float | ✓ | RAGAS faithfulness [0,1] |
| `answer_relevancy` | float | ✓ | RAGAS answer relevancy [0,1] |
| `answer_correctness` | float | ✓ | RAGAS answer correctness [0,1] |
| `judge_model` | string | ✓ | e.g., "ollama:minimax-m3:cloud" |

### StatisticalResult
**Source**: `evaluation/results/statistical_results.json`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `metric_name` | string | ✓ | One of: context_precision, context_recall, faithfulness, answer_relevancy, answer_correctness |
| `condition_A_mean` | float | ✓ | Mean score for Condition A |
| `condition_B_mean` | float | ✓ | Mean score for Condition B |
| `mean_delta` | float | ✓ | A - B (positive = A better) |
| `p_value` | float | ✓ | Raw p-value from paired test |
| `p_value_adjusted` | float | ✓ | After Benjamini-Hochberg correction |
| `effect_size` | float | ✓ | Cohen's d (t-test) or rank-biserial (Wilcoxon) |
| `effect_size_interpretation` | enum("negligible", "small", "medium", "large") | ✓ | Per conventional thresholds |
| `significant` | boolean | ✓ | `p_value_adjusted < 0.05` |
| `test_used` | enum("paired_t_test", "wilcoxon_signed_rank") | ✓ | Selected by Shapiro-Wilk on deltas |
| `shapiro_p_value` | float | ✓ | Normality test p-value |
| `slice_analysis` | object | ✗ | `{correct_classifier: {...}, incorrect_classifier: {...}}` secondary results |

### DatasetMetadata
**Source**: `evaluation/dataset/metadata.json`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `version` | string | ✓ | e.g., "v1" |
| `sha256` | string | ✓ | SHA-256 of ticket_eval_v1.jsonl |
| `size` | integer | ✓ | Number of questions (100) |
| `category_distribution` | object[string, integer] | ✓ | Counts per SVM category |
| `ambiguous_count` | integer | ✓ | Number with `is_ambiguous=true` |
| `created_at` | ISO8601 datetime | ✓ | Freeze timestamp |
| `generation_method` | string | ✓ | "hybrid: ragas_testsetgenerator + human_review" |

## Relationships

```
EvaluationQuestion (1) ───< (1) PipelineOutput[Condition A]
       │
       └───< (1) PipelineOutput[Condition B]

EvaluationQuestion (1) ───< (1) RAGASScoreRecord[Condition A]
       │
       └───< (1) RAGASScoreRecord[Condition B]

RAGASScoreRecord (n) ───> (1) StatisticalResult (per metric)
```

## Validation Rules

1. **Dataset freeze**: `sha256` in metadata must match actual file hash before any evaluation run
2. **Category coverage**: Every SVM-trained category must appear ≥1 time in `true_category`
3. **Traceability**: Every `reference_contexts[i].clean_csv_row_id` must exist in `clean.csv`
4. **Condition parity**: Condition A and B outputs must have identical `question_id` sets
5. **Judge consistency**: All RAGASScoreRecords in a run must share the same `judge_model`
6. **Statistical pairing**: Tests require exactly paired scores per question per metric