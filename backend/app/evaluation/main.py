import asyncio
import argparse
import logging
from pathlib import Path

from app.evaluation.dataset import create_dataset, DEFAULT_CLEAN_CSV
from app.evaluation.runner import run_both_conditions
from app.evaluation.scorer import score_outputs, DEFAULT_OUTPUT as DEFAULT_SCORES
from app.evaluation.stats import analyze_scores, DEFAULT_OUTPUT as DEFAULT_STATS
from app.evaluation.report import generate_report, DEFAULT_OUTPUT as DEFAULT_REPORT
from app.evaluation.regression import run_regression


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


BACKEND_DIR = Path(__file__).resolve().parent.parent.parent

DEFAULT_DATASET = str(BACKEND_DIR / "evaluation" / "dataset" / "ticket_eval_v1.jsonl")
DEFAULT_METADATA = str(BACKEND_DIR / "evaluation" / "dataset" / "metadata.json")
DEFAULT_OUTPUT_DIR = str(BACKEND_DIR / "evaluation" / "results")


async def run_all(
    dataset: str = DEFAULT_DATASET,
    metadata: str = DEFAULT_METADATA,
    output_dir: str = DEFAULT_OUTPUT_DIR,
    skip_dataset: bool = False,
    n_questions: int = 100,
    seed: int = 42,
    delay: float = 0.5,
    judge: str = "ollama:minimax-m3:cloud",
    alpha: float = 0.05,
    correction: str = "benjamini-hochberg",
    regression: bool = False,
) -> None:
    output_dir_obj = Path(output_dir)
    output_dir_obj.mkdir(parents=True, exist_ok=True)
    Path(dataset).parent.mkdir(parents=True, exist_ok=True)

    if regression:
        logger.info("Running regression evaluation on test_queries.json...")
        test_queries_path = str(BACKEND_DIR / "evaluation" / "test_queries.json")
        regression_output = str(output_dir_obj / "regression_results.json")
        await run_regression(
            test_queries_path=test_queries_path,
            output_path=regression_output,
        )
        logger.info("Regression complete: %s", regression_output)

    if not skip_dataset:
        logger.info("Step 1: Creating evaluation dataset (%d questions)...", n_questions)
        dataset, metadata = create_dataset(
            clean_csv_path=DEFAULT_CLEAN_CSV,
            n_questions=n_questions,
            output_path=dataset,
            metadata_path=metadata,
            seed=seed,
        )
        logger.info("Dataset created: %s", dataset)
    else:
        logger.info("Step 1: Skipping dataset creation (--skip-dataset)")

    logger.info("Step 2: Running both pipeline conditions...")
    path_a = str(output_dir_obj / "condition_a_outputs.jsonl")
    path_b = str(output_dir_obj / "condition_b_outputs.jsonl")
    await run_both_conditions(
        dataset_path=dataset,
        output_dir=output_dir,
    )
    scores = str(output_dir_obj / "ragas_scores.csv")
    logger.info("Pipeline outputs: %s, %s", path_a, path_b)

    logger.info("Step 3: Scoring with RAGAS...")
    score_outputs(
        condition_a_path=path_a,
        condition_b_path=path_b,
        dataset_path=dataset,
        output_path=scores,
    )
    logger.info("Scores: %s", scores)

    logger.info("Step 4: Statistical analysis...")
    stats_output = str(output_dir_obj / "statistical_results.json")
    analyze_scores(
        scores_path=scores,
        output_path=stats_output,
        alpha=alpha,
        correction=correction,
    )
    logger.info("Statistical results: %s", stats_output)

    logger.info("Step 5: Generating report...")
    report_output = str(output_dir_obj / "report.md")
    generate_report(
        stats_path=stats_output,
        scores_path=scores,
        dataset_path=dataset,
        output_path=report_output,
    )
    logger.info("Report: %s", report_output)

    logger.info("Evaluation complete.")
    logger.info("Dataset: %s", dataset)
    logger.info("Metadata: %s", metadata)
    logger.info("Scores: %s", scores)
    logger.info("Statistical results: %s", stats_output)
    logger.info("Report: %s", report_output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run full RAG evaluation pipeline")
    parser.add_argument("--dataset", default=DEFAULT_DATASET, help="Dataset JSONL path")
    parser.add_argument("--metadata", default=DEFAULT_METADATA, help="Metadata JSON path")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="Output directory")
    parser.add_argument("--skip-dataset", action="store_true", help="Skip dataset creation")
    parser.add_argument("--n", type=int, default=100, help="Number of questions")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--delay", type=float, default=0.5, help="Delay between requests")
    parser.add_argument("--judge", default="ollama:minimax-m3:cloud", help="Judge model")
    parser.add_argument("--alpha", type=float, default=0.05, help="Significance level")
    parser.add_argument("--correction", default="benjamini-hochberg", help="Correction method")
    parser.add_argument("--regression", action="store_true", help="Run regression evaluation first")
    args = parser.parse_args()

    asyncio.run(run_all(
        dataset=args.dataset,
        metadata=args.metadata,
        output_dir=args.output_dir,
        skip_dataset=args.skip_dataset,
        n_questions=args.n,
        seed=args.seed,
        delay=args.delay,
        judge=args.judge,
        alpha=args.alpha,
        correction=args.correction,
        regression=args.regression,
    ))
