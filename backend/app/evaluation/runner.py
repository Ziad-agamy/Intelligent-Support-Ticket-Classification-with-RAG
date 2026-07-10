import asyncio
import json
import time
import argparse
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Literal
from uuid import uuid4

from pydantic import BaseModel

from app.core.pipeline import TicketProcessingPipeline
from app.evaluation.dataset import load_dataset, EvaluationQuestion


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


BACKEND_DIR = Path(__file__).resolve().parent.parent.parent


class RetrievedContext(BaseModel):
    text: str
    score: float
    metadata: dict


class PipelineOutput(BaseModel):
    question_id: str
    condition: Literal["A", "B"]
    predicted_category: Optional[str] = None
    retrieved_contexts: list[RetrievedContext] = []
    generated_answer: str
    latency_ms: Optional[int] = None
    retrieval_params: Optional[dict] = None


class PipelineFactory:
    _instance: Optional["PipelineFactory"] = None
    _pipeline: Optional[TicketProcessingPipeline] = None

    def __new__(cls) -> "PipelineFactory":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._pipeline = TicketProcessingPipeline()
        return cls._instance

    @property
    def pipeline(self) -> TicketProcessingPipeline:
        return self._pipeline


async def run_condition(
    dataset_path: str,
    condition: Literal["A", "B"],
    output_path: str,
    use_category_filter: Optional[bool] = None,
    pipeline: Optional[TicketProcessingPipeline] = None,
    batch_size: int = 10,
    delay_seconds: float = 0.5,
) -> str:
    if use_category_filter is None:
        use_category_filter = condition == "A"

    if pipeline is None:
        pipeline = PipelineFactory().pipeline

    questions = load_dataset(dataset_path)
    output_path_obj = Path(output_path)
    output_path_obj.parent.mkdir(parents=True, exist_ok=True)

    outputs: list[PipelineOutput] = []
    total = len(questions)
    start_time = time.time()

    with open(output_path, "w", encoding="utf-8") as f:
        for idx, q in enumerate(questions):
            q_start = time.time()
            request_id = str(uuid4())
            error_class: Optional[str] = None
            output = PipelineOutput(
                question_id=q.id,
                condition=condition,
            )

            try:
                answer, predicted_cat = await pipeline.run_pipeline_eval(
                    q.question, use_category_filter
                )
                output.generated_answer = answer
                output.predicted_category = predicted_cat
                output.retrieval_params = {"use_category_filter": use_category_filter}
            except Exception as e:
                error_class = type(e).__name__
                output.generated_answer = ""
                logger.error(
                    "[%s] Question %d/%d failed: %s",
                    request_id, idx + 1, total, error_class,
                )

            elapsed_ms = int((time.time() - q_start) * 1000)
            output.latency_ms = elapsed_ms

            meta = {
                "request_id": request_id,
                "question_idx": idx,
                "condition": condition,
                "latency_ms": elapsed_ms,
                "error_class": error_class,
            }
            logger.info(
                "[%(request_id)s] Q%(question_idx)d/%(total)d %(condition)s %(latency_ms)dms%(error)s",
                {
                    **meta,
                    "total": total,
                    "error": f" {error_class}" if error_class else "",
                },
            )

            f.write(output.model_dump_json() + "\n")
            f.flush()

            if idx < total - 1 and delay_seconds > 0:
                await asyncio.sleep(delay_seconds)

    elapsed = time.time() - start_time
    logger.info(
        "Condition %s complete: %d questions in %.1fs (%.1f ms/q)",
        condition, total, elapsed, (elapsed / total) * 1000 if total else 0,
    )

    return output_path


async def run_both_conditions(
    dataset_path: str,
    output_dir: str = "evaluation/results/",
    pipeline: Optional[TicketProcessingPipeline] = None,
) -> tuple[str, str]:
    if pipeline is None:
        pipeline = PipelineFactory().pipeline

    output_dir_obj = Path(output_dir)
    output_dir_obj.mkdir(parents=True, exist_ok=True)

    path_a = str(output_dir_obj / "condition_a_outputs.jsonl")
    path_b = str(output_dir_obj / "condition_b_outputs.jsonl")

    logger.info("Running Condition A (with classifier)...")
    await run_condition(
        dataset_path=dataset_path,
        condition="A",
        output_path=path_a,
        use_category_filter=True,
        pipeline=pipeline,
    )

    logger.info("Running Condition B (without classifier)...")
    await run_condition(
        dataset_path=dataset_path,
        condition="B",
        output_path=path_b,
        use_category_filter=False,
        pipeline=pipeline,
    )

    logger.info("Both conditions complete: %s, %s", path_a, path_b)
    return path_a, path_b


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run pipeline condition evaluation")
    parser.add_argument("--dataset", required=True, help="Path to frozen dataset JSONL")
    parser.add_argument("--condition", choices=["A", "B"], required=True, help="Condition to run")
    parser.add_argument("--output", required=True, help="Output JSONL path")
    parser.add_argument("--delay", type=float, default=0.5, help="Delay between requests (seconds)")
    parser.add_argument("--batch-size", type=int, default=10, help="Batch size for progress logging")
    args = parser.parse_args()

    asyncio.run(
        run_condition(
            dataset_path=args.dataset,
            condition=args.condition,
            output_path=args.output,
            delay_seconds=args.delay,
            batch_size=args.batch_size,
        )
    )
