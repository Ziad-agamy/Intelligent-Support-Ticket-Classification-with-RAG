import json
import argparse
import logging
from pathlib import Path

from app.core.pipeline import TicketProcessingPipeline


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_TEST_QUERIES = str(BACKEND_DIR / "evaluation" / "test_queries.json")
DEFAULT_OUTPUT = str(BACKEND_DIR / "evaluation" / "results" / "regression_results.json")


async def run_regression(
    test_queries_path: str = DEFAULT_TEST_QUERIES,
    output_path: str = DEFAULT_OUTPUT,
) -> str:
    with open(test_queries_path, "r", encoding="utf-8") as f:
        test_cases = json.load(f)

    pipeline = TicketProcessingPipeline()
    results: list[dict] = []

    for tc in test_cases:
        qid = tc.get("id", "unknown")
        question = tc.get("question", "")
        expected_contains = tc.get("expected_answer_contains", [])

        answer = await pipeline.run_pipeline(question, use_category_filter=True)

        if expected_contains:
            answer_lower = answer.lower()
            matches = [
                kw for kw in expected_contains if kw.lower() in answer_lower
            ]
            passed = len(matches) == len(expected_contains)
        else:
            matches = []
            passed = bool(answer.strip())

        results.append({
            "id": qid,
            "question": question,
            "generated_answer": answer,
            "expected_keywords": expected_contains,
            "matched_keywords": matches,
            "passed": passed,
        })

        status = "PASS" if passed else "FAIL"
        logger.info("[%s] %s: %s (%d/%d keywords matched)", status, qid, question, len(matches), len(expected_contains))

    pass_count = sum(1 for r in results if r["passed"])
    total = len(results)
    summary = {
        "total": total,
        "passed": pass_count,
        "failed": total - pass_count,
        "pass_rate": round(pass_count / total * 100, 1) if total > 0 else 0,
        "results": results,
    }

    output_path_obj = Path(output_path)
    output_path_obj.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    logger.info("Regression complete: %d/%d passed (%.1f%%)", pass_count, total, summary["pass_rate"])
    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run regression evaluation")
    parser.add_argument("--test-queries", default=DEFAULT_TEST_QUERIES, help="Path to test_queries.json")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="Output JSON path")
    args = parser.parse_args()

    import asyncio
    asyncio.run(run_regression(
        test_queries_path=args.test_queries,
        output_path=args.output,
    ))
