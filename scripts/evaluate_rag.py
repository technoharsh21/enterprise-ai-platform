
import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from app.db.session import SessionLocal
from app.services.semantic_search import semantic_search
from app.services.hybrid_search import hybrid_search
from app.services.evaluation import (
    precision_at_k,
    precision_at_1,
    recall_at_k,
    reciprocal_rank,
    mean_reciprocal_rank,
)


console = Console()

DATASET_PATH = Path("tests/evaluation/rag_eval_dataset.json")

# This must match the owner ID of the evaluation documents.
OWNER_ID = 2


def load_dataset():
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def evaluate_strategy(db, dataset, search_function, strategy_name):
    """Evaluate one retrieval strategy against the dataset."""

    precision_scores = []
    precision_at_1_scores = []
    recall_scores = []
    evaluation_results = []

    console.print(f"\n[bold cyan]Evaluating {strategy_name}[/bold cyan]")

    for test_case in dataset:
        question_id = test_case["id"]
        question = test_case["question"]
        k = test_case["top_k"]

        relevant_chunks = {
            (chunk["document_name"], chunk["chunk_index"])
            for chunk in test_case["relevant_chunks"]
        }

        retrieved_chunks = search_function(
            db=db,
            query=question,
            owner_id=OWNER_ID,
            top_k=k,
        )

        precision = precision_at_k(
            retrieved_chunks, relevant_chunks, k
        )

        precision_one = precision_at_1(
            retrieved_chunks, relevant_chunks
        )

        recall = recall_at_k(
            retrieved_chunks, relevant_chunks, k
        )

        rr = reciprocal_rank(
            retrieved_chunks, relevant_chunks
        )

        evaluation_results.append({
            "retrieved_chunks": retrieved_chunks,
            "relevant_chunks": relevant_chunks,
        })

        precision_scores.append(precision)
        precision_at_1_scores.append(precision_one)
        recall_scores.append(recall)

        console.print(f"\n[bold]{question_id}[/bold]")
        console.print(f"[bold]Question:[/bold] {question}")

        table = Table(title=f"{strategy_name} - Top {k} Results")

        table.add_column("Rank", justify="right")
        table.add_column("Chunk Index", justify="right")
        table.add_column("Ground Truth")

        for rank, chunk in enumerate(retrieved_chunks, start=1):
            chunk_key = (
                chunk["document_name"],
                chunk["chunk_index"],
            )

            is_labelled = chunk_key in relevant_chunks

            label = (
                "[green]MATCH[/green]"
                if is_labelled
                else "[yellow]NOT LABELLED[/yellow]"
            )

            table.add_row(
                str(rank),
                str(chunk["chunk_index"]),
                label,
            )

        console.print(table)

        console.print(
            f"Precision@1: {precision_one:.2%} | "
            f"Precision@{k}: {precision:.2%} | "
            f"Recall@{k}: {recall:.2%} | "
            f"RR: {rr:.4f}"
        )

    return {
        "precision_at_1": sum(precision_at_1_scores)
        / len(precision_at_1_scores),
        "precision": sum(precision_scores)
        / len(precision_scores),
        "recall": sum(recall_scores)
        / len(recall_scores),
        "mrr": mean_reciprocal_rank(evaluation_results),
    }


def evaluate():
    dataset = load_dataset()

    if not dataset:
        console.print("[red]Evaluation dataset is empty.[/red]")
        return

    db = SessionLocal()

    try:
        semantic_metrics = evaluate_strategy(
            db=db,
            dataset=dataset,
            search_function=semantic_search,
            strategy_name="Semantic Search",
        )

        hybrid_metrics = evaluate_strategy(
            db=db,
            dataset=dataset,
            search_function=hybrid_search,
            strategy_name="Hybrid Search",
        )

        k_values = {case["top_k"] for case in dataset}

        if len(k_values) == 1:
            k_label = str(next(iter(k_values)))
        else:
            k_label = "Variable K"

        summary = Table(title="Semantic vs Hybrid Search Evaluation")

        summary.add_column("Metric")
        summary.add_column("Semantic Search", justify="right")
        summary.add_column("Hybrid Search", justify="right")
        summary.add_column("Improvement", justify="right")

        metrics = [
            ("Precision@1", "precision_at_1"),
            (f"Precision@{k_label}", "precision"),
            (f"Recall@{k_label}", "recall"),
            ("MRR", "mrr"),
        ]

        for label, key in metrics:
            semantic_value = semantic_metrics[key]
            hybrid_value = hybrid_metrics[key]
            improvement = hybrid_value - semantic_value

            if key == "mrr":
                semantic_text = f"{semantic_value:.4f}"
                hybrid_text = f"{hybrid_value:.4f}"
                improvement_text = f"{improvement:+.4f}"
            else:
                semantic_text = f"{semantic_value:.2%}"
                hybrid_text = f"{hybrid_value:.2%}"
                improvement_text = f"{improvement:+.2%}"

            color = "green" if improvement > 0 else (
                "red" if improvement < 0 else "white"
            )

            summary.add_row(
                label,
                semantic_text,
                hybrid_text,
                f"[{color}]{improvement_text}[/{color}]",
            )

        console.print("\n")
        console.print(summary)

    finally:
        db.close()


if __name__ == "__main__":
    evaluate()
