import json
import argparse
import logging
from pathlib import Path
from typing import Optional, Literal

import numpy as np
import pandas as pd
from scipy.stats import shapiro, ttest_rel, wilcoxon
from statsmodels.stats.multitest import multipletests
from pydantic import BaseModel


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_OUTPUT = str(BACKEND_DIR / "evaluation" / "results" / "statistical_results.json")


class StatisticalResult(BaseModel):
    metric_name: str
    condition_A_mean: float
    condition_B_mean: float
    mean_delta: float
    p_value: float
    p_value_adjusted: float
    effect_size: float
    effect_size_interpretation: Literal["negligible", "small", "medium", "large"]
    significant: bool
    test_used: Literal["paired_t_test", "wilcoxon_signed_rank"]
    shapiro_p_value: float
    slice_analysis: Optional[dict] = None


def _cohens_d(deltas: np.ndarray) -> float:
    d = float(np.mean(deltas) / np.std(deltas, ddof=1)) if np.std(deltas, ddof=1) > 0 else 0.0
    return d


def _rank_biserial(deltas: np.ndarray) -> float:
    n = len(deltas)
    if n == 0:
        return 0.0
    ranks = np.argsort(np.abs(deltas))
    signed_ranks = np.where(deltas > 0, ranks + 1, -(ranks + 1))
    W = np.sum(signed_ranks)
    max_W = n * (n + 1) / 2
    rb = float(W / max_W)
    return rb


def _interpret_effect_size(effect_size: float, test_used: str) -> str:
    if test_used == "paired_t_test":
        abs_es = abs(effect_size)
        if abs_es < 0.2:
            return "negligible"
        elif abs_es < 0.5:
            return "small"
        elif abs_es < 0.8:
            return "medium"
        else:
            return "large"
    else:
        abs_es = abs(effect_size)
        if abs_es < 0.1:
            return "negligible"
        elif abs_es < 0.3:
            return "small"
        elif abs_es < 0.5:
            return "medium"
        else:
            return "large"


def analyze_scores(
    scores_path: str,
    output_path: str = DEFAULT_OUTPUT,
    alpha: float = 0.05,
    correction: Literal["benjamini-hochberg", "bonferroni"] = "benjamini-hochberg",
) -> str:
    df = pd.read_csv(scores_path)

    metrics = [
        "context_precision",
        "context_recall",
        "faithfulness",
        "answer_relevancy",
        "answer_correctness",
    ]

    wide = df.pivot_table(
        index="question_id",
        columns="condition",
        values=metrics,
    )
    wide.columns = [f"{metric}_{cond}" for metric, cond in wide.columns]

    results: list[StatisticalResult] = []
    raw_p_values: list[float] = []

    for metric in metrics:
        col_a = f"{metric}_A"
        col_b = f"{metric}_B"

        if col_a not in wide.columns or col_b not in wide.columns:
            logger.warning("Metric %s missing from one or both conditions, skipping", metric)
            continue

        scores_a = wide[col_a].dropna()
        scores_b = wide[col_b].dropna()
        common_idx = scores_a.index.intersection(scores_b.index)
        scores_a = scores_a.loc[common_idx]
        scores_b = scores_b.loc[common_idx]

        deltas = scores_a.values - scores_b.values

        if len(deltas) < 3:
            logger.warning("Not enough paired samples for metric %s, skipping", metric)
            continue

        shapiro_stat, shapiro_p = shapiro(deltas)
        use_ttest = shapiro_p > 0.05

        if use_ttest:
            stat, p_val = ttest_rel(scores_a.values, scores_b.values)
            es = _cohens_d(deltas)
            test_used = "paired_t_test"
        else:
            stat, p_val = wilcoxon(scores_a.values, scores_b.values, alternative="two-sided")
            es = _rank_biserial(deltas)
            test_used = "wilcoxon_signed_rank"

        raw_p_values.append(p_val)
        mean_a = float(np.mean(scores_a.values))
        mean_b = float(np.mean(scores_b.values))
        mean_delta = float(np.mean(deltas))

        results.append(
            StatisticalResult(
                metric_name=metric,
                condition_A_mean=mean_a,
                condition_B_mean=mean_b,
                mean_delta=mean_delta,
                p_value=float(p_val),
                p_value_adjusted=float(p_val),
                effect_size=float(es),
                effect_size_interpretation=_interpret_effect_size(es, test_used),
                significant=False,
                test_used=test_used,
                shapiro_p_value=float(shapiro_p),
            )
        )

    if raw_p_values and correction == "benjamini-hochberg":
        rejected, p_adjusted, _, _ = multipletests(
            raw_p_values, alpha=alpha, method="fdr_bh"
        )
        for i, res in enumerate(results):
            res.p_value_adjusted = float(p_adjusted[i])
            res.significant = bool(p_adjusted[i] < alpha)
    elif raw_p_values and correction == "bonferroni":
        rejected, p_adjusted, _, _ = multipletests(
            raw_p_values, alpha=alpha, method="bonferroni"
        )
        for i, res in enumerate(results):
            res.p_value_adjusted = float(p_adjusted[i])
            res.significant = bool(p_adjusted[i] < alpha)

    output_path_obj = Path(output_path)
    output_path_obj.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump([r.model_dump() for r in results], f, indent=2, default=str)

    logger.info(
        "Statistical analysis complete: %d metrics to %s",
        len(results), output_path,
    )
    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run statistical analysis on RAGAS scores")
    parser.add_argument("--scores", required=True, help="Path to ragas_scores.csv")
    parser.add_argument("--correction", choices=["benjamini-hochberg", "bonferroni"],
                        default="benjamini-hochberg", help="Multiple comparison correction")
    parser.add_argument("--alpha", type=float, default=0.05, help="Significance level")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="Output JSON path")
    args = parser.parse_args()

    analyze_scores(
        scores_path=args.scores,
        output_path=args.output,
        alpha=args.alpha,
        correction=args.correction,
    )
