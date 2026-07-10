import csv
import json
import argparse
import logging
from pathlib import Path
from typing import Optional, Literal

import pandas as pd
from langchain_ollama import ChatOllama
from ragas import evaluate
from ragas.metrics import (
    context_precision,
    context_recall,
    faithfulness,
    answer_relevancy,
    answer_correctness,
)
from pydantic import BaseModel

from app.config import settings
from app.evaluation.dataset import load_dataset, EvaluationQuestion


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_OUTPUT = str(BACKEND_DIR / "evaluation" / "results" / "ragas_scores.csv")


class RAGASScoreRecord(BaseModel):
    question_id: str
    condition: Literal["A", "B"]
    context_precision: float
    context_recall: float
    faithfulness: float
    answer_relevancy: float
    answer_correctness: float
    judge_model: str


ALL_METRICS = [
    "context_precision",
    "context_recall",
    "faithfulness",
    "answer_relevancy",
    "answer_correctness",
]

RAGAS_METRIC_MAP = {
    "context_precision": context_precision,
    "context_recall": context_recall,
    "faithfulness": faithfulness,
    "answer_relevancy": answer_relevancy,
    "answer_correctness": answer_correctness,
}


def _load_outputs(path: str) -> list[dict]:
    outputs: list[dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                outputs.append(json.loads(line))
    return outputs


def score_outputs(
    condition_a_path: str,
    condition_b_path: str,
    dataset_path: str,
    judge_llm: Optional[object] = None,
    output_path: str = DEFAULT_OUTPUT,
    metrics: Optional[list[str]] = None,
) -> str:
    if metrics is None:
        metrics = ALL_METRICS

    if judge_llm is None:
        judge_llm = ChatOllama(
            model="minimax-m3:cloud",
            api_key=settings.OLLAMA_API_KEY,
            base_url=settings.OLLAMA_BASE_URL,
            temperature=0.0,
        )

    questions: list[EvaluationQuestion] = load_dataset(dataset_path)
    question_map = {q.id: q for q in questions}

    outputs_a = _load_outputs(condition_a_path)
    outputs_b = _load_outputs(condition_b_path)

    ragas_metrics = [RAGAS_METRIC_MAP[m] for m in metrics if m in RAGAS_METRIC_MAP]

    judge_model_name = f"ollama:minimax-m3:cloud"

    output_path_obj = Path(output_path)
    output_path_obj.parent.mkdir(parents=True, exist_ok=True)

    all_records: list[RAGASScoreRecord] = []

    for condition, outputs in [("A", outputs_a), ("B", outputs_b)]:
        for out in outputs:
            qid = out.get("question_id", "")
            question_obj = question_map.get(qid)
            if question_obj is None:
                logger.warning("Question %s not found in dataset, skipping", qid)
                continue

            eval_data = {
                "question": [question_obj.question],
                "answer": [out.get("generated_answer", "")],
                "contexts": [
                    [rc.get("text", "") for rc in out.get("retrieved_contexts", [])]
                ],
                "ground_truth": [question_obj.reference_answer],
                "ground_truth_contexts": [
                    [rc.text for rc in question_obj.reference_contexts]
                ],
            }

            try:
                eval_df = pd.DataFrame(eval_data)

                def is_dataset_format(df):
                    return False

                result = evaluate(
                    dataset=eval_df,
                    metrics=ragas_metrics,
                    llm=judge_llm,
                )

                record = RAGASScoreRecord(
                    question_id=qid,
                    condition=condition,
                    context_precision=float(result.get("context_precision", [float("nan")])[0]),
                    context_recall=float(result.get("context_recall", [float("nan")])[0]),
                    faithfulness=float(result.get("faithfulness", [float("nan")])[0]),
                    answer_relevancy=float(result.get("answer_relevancy", [float("nan")])[0]),
                    answer_correctness=float(result.get("answer_correctness", [float("nan")])[0]),
                    judge_model=judge_model_name,
                )
            except Exception as e:
                logger.warning("Scoring failed for question %s: %s", qid, e)
                record = RAGASScoreRecord(
                    question_id=qid,
                    condition=condition,
                    context_precision=float("nan"),
                    context_recall=float("nan"),
                    faithfulness=float("nan"),
                    answer_relevancy=float("nan"),
                    answer_correctness=float("nan"),
                    judge_model=judge_model_name,
                )

            all_records.append(record)

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "question_id",
                "condition",
                "context_precision",
                "context_recall",
                "faithfulness",
                "answer_relevancy",
                "answer_correctness",
                "judge_model",
            ],
        )
        writer.writeheader()
        for rec in all_records:
            writer.writerow(rec.model_dump())

    logger.info(
        "Scoring complete: %d records written to %s", len(all_records), output_path
    )
    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Score pipeline outputs with RAGAS")
    parser.add_argument("--outputs", nargs=2, required=True, metavar=("A_PATH", "B_PATH"),
                        help="Paths to condition A and B output JSONLs")
    parser.add_argument("--dataset", required=True, help="Path to frozen dataset JSONL")
    parser.add_argument("--judge", default="ollama:minimax-m3:cloud", help="Judge model identifier")
    parser.add_argument("--metrics", nargs="+", default=ALL_METRICS, choices=ALL_METRICS,
                        help="Metrics to compute")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="Output CSV path")
    args = parser.parse_args()

    score_outputs(
        condition_a_path=args.outputs[0],
        condition_b_path=args.outputs[1],
        dataset_path=args.dataset,
        output_path=args.output,
        metrics=args.metrics,
    )
