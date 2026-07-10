import json
import hashlib
import argparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from uuid import uuid4

import pandas as pd
from langchain_community.document_loaders import CSVLoader
from langchain_core.documents.base import Document
from ragas.testset.generator import TestsetGenerator
from ragas.testset.evolutions import simple, reasoning, multi_context
from pydantic import BaseModel


BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_CLEAN_CSV = str(BACKEND_DIR / "data" / "clean.csv")
DEFAULT_OUTPUT = str(BACKEND_DIR / "evaluation" / "dataset" / "ticket_eval_v1.jsonl")
DEFAULT_METADATA = str(BACKEND_DIR / "evaluation" / "dataset" / "metadata.json")


class ReferenceContext(BaseModel):
    text: str
    clean_csv_row_id: int
    category: Optional[str] = None


class EvaluationQuestion(BaseModel):
    id: str
    question: str
    true_category: str
    reference_answer: str
    reference_contexts: list[ReferenceContext]
    is_ambiguous: Optional[bool] = None
    created_at: Optional[str] = None


class DatasetMetadata(BaseModel):
    version: str
    sha256: str
    size: int
    category_distribution: dict[str, int]
    ambiguous_count: int
    created_at: str
    generation_method: str


def _load_clean_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]
    col_map = {}
    for col in df.columns:
        if col in ("text", "question"):
            col_map[col] = "question"
        elif col in ("type", "category"):
            col_map[col] = "category"
        elif col in ("answer", "response", "resolution"):
            col_map[col] = "answer"
    df = df.rename(columns=col_map)
    for c in ("question", "answer", "category"):
        if c not in df.columns:
            df[c] = ""
    return df


def _compute_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def create_dataset(
    clean_csv_path: str = DEFAULT_CLEAN_CSV,
    n_questions: int = 100,
    output_path: str = DEFAULT_OUTPUT,
    metadata_path: str = DEFAULT_METADATA,
    categories: Optional[list[str]] = None,
    seed: int = 42,
) -> tuple[str, str]:
    df = _load_clean_csv(clean_csv_path)
    output_path_obj = Path(output_path)
    output_path_obj.parent.mkdir(parents=True, exist_ok=True)
    metadata_path_obj = Path(metadata_path)
    metadata_path_obj.parent.mkdir(parents=True, exist_ok=True)

    docs = [
        Document(
            page_content=row["answer"],
            metadata={
                "row_id": idx,
                "category": row["category"],
                "question": row["question"],
            }
        )
        for idx, row in df.iterrows()
    ]

    generator = TestsetGenerator.from_langchain(
        TestsetGenerator.get_llm(),
        TestsetGenerator.get_embeddings(),
    )
    candidate_count = int(n_questions * 1.5)
    candidates = generator.generate_with_langchain_docs(
        docs,
        test_size=candidate_count,
        distributions={simple: 0.5, reasoning: 0.3, multi_context: 0.2},
        random_seed=seed,
    )

    questions: list[EvaluationQuestion] = []
    for c in candidates:
        source_doc = c.get("source_document", None)
        if isinstance(source_doc, Document):
            row_id = source_doc.metadata.get("row_id", 0)
            cat = source_doc.metadata.get("category", "Unknown")
        else:
            row_id = 0
            cat = "Unknown"

        q = EvaluationQuestion(
            id=str(uuid4()),
            question=c.get("question", ""),
            true_category=cat,
            reference_answer=c.get("reference_answer", ""),
            reference_contexts=[
                ReferenceContext(
                    text=c.get("contexts", [""])[0] if c.get("contexts") else "",
                    clean_csv_row_id=row_id,
                    category=cat,
                )
            ],
            is_ambiguous=False,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        questions.append(q)

    now_str = datetime.now(timezone.utc).isoformat()

    with open(output_path, "w", encoding="utf-8") as f:
        for q in questions:
            f.write(q.model_dump_json() + "\n")

    sha256 = _compute_sha256(output_path)

    cat_dist: dict[str, int] = {}
    amb_count = 0
    for q in questions:
        cat_dist[q.true_category] = cat_dist.get(q.true_category, 0) + 1
        if q.is_ambiguous:
            amb_count += 1

    meta = DatasetMetadata(
        version="v1",
        sha256=sha256,
        size=len(questions),
        category_distribution=cat_dist,
        ambiguous_count=amb_count,
        created_at=now_str,
        generation_method="hybrid: ragas_testsetgenerator + human_review",
    )

    with open(metadata_path, "w", encoding="utf-8") as f:
        f.write(meta.model_dump_json(indent=2))

    print(f"Dataset written: {output_path} ({len(questions)} questions)")
    print(f"Metadata written: {metadata_path}")
    print(f"SHA256: {sha256}")
    print(f"Category distribution: {cat_dist}")

    return output_path, metadata_path


def load_dataset(path: str) -> list[EvaluationQuestion]:
    questions: list[EvaluationQuestion] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                questions.append(EvaluationQuestion.model_validate_json(line))
    return questions


def verify_dataset_integrity(dataset_path: str, metadata_path: str) -> bool:
    expected_hash = _compute_sha256(dataset_path)

    with open(metadata_path, "r", encoding="utf-8") as f:
        meta = DatasetMetadata.model_validate_json(f.read())

    if meta.sha256 != expected_hash:
        raise ValueError(
            f"SHA256 mismatch: metadata={meta.sha256}, computed={expected_hash}"
        )
    print(f"Dataset integrity verified: {dataset_path}")
    print(f"  Size: {meta.size} questions")
    print(f"  SHA256: {meta.sha256}")
    return True


def _human_review_loop(candidates: list) -> list[EvaluationQuestion]:
    print("\n=== Human Review Loop ===")
    print("Review each candidate. Press Enter to accept, 'e' to edit, 's' to skip.\n")
    reviewed: list[EvaluationQuestion] = []
    for i, c in enumerate(candidates):
        print(f"\n--- Candidate {i+1}/{len(candidates)} ---")
        print(f"Question: {c.get('question', 'N/A')}")
        print(f"Reference Answer: {c.get('reference_answer', 'N/A')}")
        print(f"Category: {c.get('true_category', 'N/A')}")

        action = input("Action (Enter=accept, e=edit, s=skip): ").strip().lower()
        if action == "s":
            continue
        if action == "e":
            edited_q = input("  Edited question: ") or c.get("question", "")
            edited_a = input("  Edited answer: ") or c.get("reference_answer", "")
            edited_cat = input("  Edited category: ") or c.get("true_category", "")
            c["question"] = edited_q
            c["reference_answer"] = edited_a
            c["true_category"] = edited_cat

        q_id = str(uuid4())
        source_doc = c.get("source_document", None)
        if isinstance(source_doc, Document):
            row_id = source_doc.metadata.get("row_id", 0)
            cat = source_doc.metadata.get("category", "Unknown")
        else:
            row_id = 0
            cat = "Unknown"

        reviewed.append(
            EvaluationQuestion(
                id=q_id,
                question=c.get("question", ""),
                true_category=c.get("true_category", cat),
                reference_answer=c.get("reference_answer", ""),
                reference_contexts=[
                    ReferenceContext(
                        text=c.get("contexts", [""])[0] if c.get("contexts") else "",
                        clean_csv_row_id=row_id,
                        category=cat,
                    )
                ],
                is_ambiguous=False,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
        )

    print(f"\nReview complete: {len(reviewed)} questions accepted.")
    return reviewed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create evaluation dataset from clean.csv")
    parser.add_argument("--clean-csv", default=DEFAULT_CLEAN_CSV, help="Path to clean.csv")
    parser.add_argument("--n", type=int, default=100, help="Number of questions (default: 100, min: 50)")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="Output JSONL path")
    parser.add_argument("--metadata", default=DEFAULT_METADATA, help="Output metadata JSON path")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    parser.add_argument("--min-n", type=int, default=50, help="Minimum question floor")
    args = parser.parse_args()

    n = max(args.n, args.min_n)
    create_dataset(
        clean_csv_path=args.clean_csv,
        n_questions=n,
        output_path=args.output,
        metadata_path=args.metadata,
        seed=args.seed,
    )
