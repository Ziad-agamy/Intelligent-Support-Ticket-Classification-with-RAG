import json
import argparse
import logging
from pathlib import Path

import pandas as pd

from app.evaluation.dataset import load_dataset, DatasetMetadata


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_OUTPUT = str(BACKEND_DIR / "evaluation" / "results" / "report.md")
METRICS_DISPLAY = {
    "context_precision": "Context Precision",
    "context_recall": "Context Recall",
    "faithfulness": "Faithfulness",
    "answer_relevancy": "Answer Relevancy",
    "answer_correctness": "Answer Correctness",
}


def _load_metadata(metadata_path: str) -> DatasetMetadata:
    with open(metadata_path, "r", encoding="utf-8") as f:
        return DatasetMetadata.model_validate_json(f.read())


def _format_val(v: float) -> str:
    if pd.isna(v):
        return "NaN"
    return f"{v:.4f}"


def generate_report(
    stats_path: str,
    scores_path: str,
    dataset_path: str,
    output_path: str = DEFAULT_OUTPUT,
) -> str:
    questions = load_dataset(dataset_path)
    scores_df = pd.read_csv(scores_path)

    with open(stats_path, "r", encoding="utf-8") as f:
        stats_results = json.load(f)

    metadata_path = str(
        Path(dataset_path).parent / "metadata.json"
    )
    if Path(metadata_path).exists():
        metadata = _load_metadata(metadata_path)
    else:
        metadata = None

    lines: list[str] = []
    lines.append("# RAG Evaluation Report")
    lines.append("")
    lines.append(f"*Generated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}*")
    lines.append("")

    if metadata:
        lines.append("## Dataset Summary")
        lines.append("")
        lines.append(f"- **Version**: {metadata.version}")
        lines.append(f"- **Size**: {metadata.size} questions")
        lines.append(f"- **SHA256**: `{metadata.sha256}`")
        lines.append(f"- **Ambiguous**: {metadata.ambiguous_count}")
        lines.append(f"- **Generation Method**: {metadata.generation_method}")
        lines.append(f"- **Created**: {metadata.created_at}")
        lines.append("")
        lines.append("### Category Distribution")
        lines.append("")
        lines.append("| Category | Count |")
        lines.append("|----------|-------|")
        for cat, count in sorted(metadata.category_distribution.items()):
            lines.append(f"| {cat} | {count} |")
        lines.append("")

    lines.append("## Per-Condition Metric Scores")
    lines.append("")
    lines.append(f"| Metric | Condition A (with classifier) | Condition B (without classifier) |")
    lines.append(f"|--------|-------------------------------|----------------------------------|")

    metrics = [
        "context_precision",
        "context_recall",
        "faithfulness",
        "answer_relevancy",
        "answer_correctness",
    ]
    for metric in metrics:
        a_scores = scores_df.loc[scores_df["condition"] == "A", metric].dropna()
        b_scores = scores_df.loc[scores_df["condition"] == "B", metric].dropna()
        a_mean = a_scores.mean()
        a_std = a_scores.std()
        b_mean = b_scores.mean()
        b_std = b_scores.std()
        a_str = f"{_format_val(a_mean)} ± {_format_val(a_std)}" if not pd.isna(a_mean) else "NaN"
        b_str = f"{_format_val(b_mean)} ± {_format_val(b_std)}" if not pd.isna(b_mean) else "NaN"
        display = METRICS_DISPLAY.get(metric, metric)
        lines.append(f"| {display} | {a_str} | {b_str} |")
    lines.append("")

    lines.append("## Statistical Results")
    lines.append("")
    lines.append("| Metric | Mean Δ (A−B) | p-value | p-value (adj.) | Effect Size | Interpretation | Significant | Test Used |")
    lines.append("|--------|-------------|---------|----------------|-------------|----------------|-------------|-----------|")

    for r in stats_results:
        display = METRICS_DISPLAY.get(r["metric_name"], r["metric_name"])
        delta = _format_val(r["mean_delta"])
        p_raw = _format_val(r["p_value"])
        p_adj = _format_val(r["p_value_adjusted"])
        es = _format_val(r["effect_size"])
        sig = "✓ Yes" if r["significant"] else "✗ No"
        lines.append(
            f"| {display} | {delta} | {p_raw} | {p_adj} | {es} | "
            f"{r['effect_size_interpretation']} | {sig} | {r['test_used']} |"
        )
    lines.append("")

    lines.append("## Secondary Slice Analysis")
    lines.append("")
    lines.append("*Classifier Correct vs. Incorrect predictions (Condition A only)*")
    lines.append("")
    lines.append("| Metric | Correct Classifier | Incorrect Classifier |")
    lines.append("|--------|--------------------|--------------------|")

    for metric in metrics:
        output_a = scores_df[scores_df["condition"] == "A"]
        a_metric = output_a[[
            "question_id",
            metric,
        ]].copy()

        has_slice = all("slice_analysis" in r for r in stats_results)
        if has_slice and stats_results:
            for r in stats_results:
                if r["metric_name"] == metric and r.get("slice_analysis"):
                    sa = r["slice_analysis"]
                    correct_mean = sa.get("correct_classifier", {}).get("mean", "N/A")
                    incorrect_mean = sa.get("incorrect_classifier", {}).get("mean", "N/A")
                    display = METRICS_DISPLAY.get(metric, metric)
                    lines.append(
                        f"| {display} | {_format_val(correct_mean) if isinstance(correct_mean, float) else correct_mean} | "
                        f"{_format_val(incorrect_mean) if isinstance(incorrect_mean, float) else incorrect_mean} |"
                    )
    lines.append("")

    lines.append("## Conclusion")
    lines.append("")

    sig_metrics = [r for r in stats_results if r["significant"]]
    non_sig_metrics = [r for r in stats_results if not r["significant"]]

    if sig_metrics:
        sig_detail = "; ".join(
            f"{METRICS_DISPLAY.get(r['metric_name'], r['metric_name'])}: "
            f"p={_format_val(r['p_value_adjusted'])}, "
            f"d={_format_val(r['effect_size'])} "
            f"({r['effect_size_interpretation']})"
            for r in sig_metrics
        )
        non_sig_detail = "; ".join(
            f"{METRICS_DISPLAY.get(r['metric_name'], r['metric_name'])}: "
            f"p={_format_val(r['p_value_adjusted'])}"
            for r in non_sig_metrics
        ) if non_sig_metrics else "all metrics significantly different"

        effect_sizes = [abs(r["effect_size"]) for r in sig_metrics]
        avg_es = sum(effect_sizes) / len(effect_sizes) if effect_sizes else 0
        if avg_es < 0.2:
            es_desc = "small"
        elif avg_es < 0.5:
            es_desc = "small to medium"
        elif avg_es < 0.8:
            es_desc = "medium"
        else:
            es_desc = "large"

        lines.append(
            f"The SVM classifier significantly improves retrieval/answer quality "
            f"({sig_detail}). "
            f"Effect sizes are {es_desc}. "
            f"Recommendation: keep the category filter in production."
        )
    else:
        non_sig_detail = "; ".join(
            f"{METRICS_DISPLAY.get(r['metric_name'], r['metric_name'])}: "
            f"p={_format_val(r['p_value_adjusted'])}"
            for r in non_sig_metrics
        ) if non_sig_metrics else "all metrics"

        effect_sizes = [abs(r["effect_size"]) for r in stats_results]
        avg_es = sum(effect_sizes) / len(effect_sizes) if effect_sizes else 0
        if avg_es < 0.2:
            es_desc = "negligible"
        elif avg_es < 0.5:
            es_desc = "small"
        else:
            es_desc = "small"

        lines.append(
            f"The SVM classifier does not significantly improve retrieval/answer quality "
            f"({non_sig_detail}). "
            f"Effect sizes are {es_desc}. "
            f"Recommendation: review classifier accuracy and consider removing the category filter in production."
        )
    lines.append("")

    output_path_obj = Path(output_path)
    output_path_obj.parent.mkdir(parents=True, exist_ok=True)

    report = "\n".join(lines)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report)

    logger.info("Report generated: %s", output_path)
    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate evaluation report")
    parser.add_argument("--results", required=True, help="Path to statistical_results.json")
    parser.add_argument("--scores", required=True, help="Path to ragas_scores.csv")
    parser.add_argument("--dataset", required=True, help="Path to dataset JSONL")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="Output report path")
    args = parser.parse_args()

    generate_report(
        stats_path=args.results,
        scores_path=args.scores,
        dataset_path=args.dataset,
        output_path=args.output,
    )
