
import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from app.db.session import SessionLocal
from app.services.semantic_search import semantic_search
from app.services.hybrid_search import hybrid_search
from app.services.multi_query_retrieval import multi_query_retrieve
from app.services.reranker import rerank_documents
from app.services.hyde_retrieval import hyde_retrieve
from app.services.contextual_compression import compress_documents
from app.services.evaluation import (
    precision_at_k,
    precision_at_1,
    recall_at_k,
    reciprocal_rank,
    mean_reciprocal_rank,
)


console = Console()

DATASET_PATH = Path("tests/evaluation/rag_eval_dataset.json")

OWNER_ID = 2

RERANK_CANDIDATE_TOP_K = 20


def load_dataset():
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def evaluate_strategy(
    db,
    dataset,
    search_function,
    strategy_name,
    use_reranker=False,
    use_multi_query=False,
    use_hyde=False,
    use_compression=False,
):
    """Evaluate retrieval and optional compression strategies."""

    if sum([use_multi_query, use_hyde]) > 1:
        raise ValueError(
            "Multi-query and HyDE retrieval cannot be enabled together."
        )

    precision_scores = []
    precision_at_1_scores = []
    recall_scores = []
    evaluation_results = []

    compression_ratios = []
    relevant_chunk_retention = []

    console.print(
        f"\n[bold cyan]Evaluating {strategy_name}[/bold cyan]"
    )

    for test_case in dataset:
        question_id = test_case["id"]
        question = test_case["question"]
        k = test_case["top_k"]

        relevant_chunks = {
            (chunk["document_name"], chunk["chunk_index"])
            for chunk in test_case["relevant_chunks"]
        }

        retrieval_top_k = (
            max(RERANK_CANDIDATE_TOP_K, k)
            if use_reranker
            else k
        )

        # Step 1: Retrieve candidate chunks.
        if use_multi_query:
            retrieved_chunks = multi_query_retrieve(
                db=db,
                question=question,
                owner_id=OWNER_ID,
                candidate_top_k=retrieval_top_k,
            )

        elif use_hyde:
            retrieved_chunks = hyde_retrieve(
                db=db,
                question=question,
                owner_id=OWNER_ID,
                top_k=retrieval_top_k,
            )

        else:
            retrieved_chunks = search_function(
                db=db,
                query=question,
                owner_id=OWNER_ID,
                top_k=retrieval_top_k,
            )

        # Step 2: Apply reranking.
        if use_reranker and retrieved_chunks:
            retrieved_chunks = rerank_documents(
                query=question,
                documents=retrieved_chunks,
                top_k=k,
            )

        # Step 3: Evaluate retrieval before compression.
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

        precision_scores.append(precision)
        precision_at_1_scores.append(precision_one)
        recall_scores.append(recall)

        evaluation_results.append({
            "retrieved_chunks": retrieved_chunks,
            "relevant_chunks": relevant_chunks,
        })

        # Step 4: Apply contextual compression.
        evaluated_chunks = retrieved_chunks

        if use_compression and retrieved_chunks:
            original_characters = sum(
                len(chunk.get("content", ""))
                for chunk in retrieved_chunks
            )

            compressed_chunks = compress_documents(
                question=question,
                documents=retrieved_chunks,
            )

            compressed_characters = sum(
                len(chunk.get("content", ""))
                for chunk in compressed_chunks
            )

            compression_ratio = (
                compressed_characters / original_characters
                if original_characters
                else 0.0
            )

            compression_ratios.append(compression_ratio)

            retained_keys = {
                (chunk["document_name"], chunk["chunk_index"])
                for chunk in compressed_chunks
            }

            relevant_was_retrieved = any(
                (
                    chunk["document_name"],
                    chunk["chunk_index"],
                ) in relevant_chunks
                for chunk in retrieved_chunks
            )

            relevant_was_retained = any(
                key in relevant_chunks
                for key in retained_keys
            )

            if relevant_was_retrieved:
                relevant_chunk_retention.append(
                    1.0 if relevant_was_retained else 0.0
                )

            evaluated_chunks = compressed_chunks

        # Step 5: Display individual results.
        console.print(f"\n[bold]{question_id}[/bold]")
        console.print(f"[bold]Question:[/bold] {question}")

        table = Table(title=f"{strategy_name} - Top {k} Results")

        table.add_column("Rank", justify="right")
        table.add_column("Chunk Index", justify="right")
        table.add_column("Ground Truth")

        if use_reranker:
            table.add_column("Rerank Score", justify="right")

        for rank, chunk in enumerate(retrieved_chunks, start=1):
            chunk_key = (
                chunk["document_name"],
                chunk["chunk_index"],
            )

            label = (
                "[green]MATCH[/green]"
                if chunk_key in relevant_chunks
                else "[yellow]NOT LABELLED[/yellow]"
            )

            row = [
                str(rank),
                str(chunk["chunk_index"]),
                label,
            ]

            if use_reranker:
                row.append(
                    f"{chunk.get('rerank_score', 0.0):.4f}"
                )

            table.add_row(*row)

        console.print(table)

        if use_compression:
            console.print(
                f"Compressed chunks: {len(evaluated_chunks)} / "
                f"{len(retrieved_chunks)}"
            )

        console.print(
            f"Precision@1: {precision_one:.2%} | "
            f"Precision@{k}: {precision:.2%} | "
            f"Recall@{k}: {recall:.2%} | "
            f"RR: {rr:.4f}"
        )

    result = {
        "precision_at_1": sum(precision_at_1_scores)
        / len(precision_at_1_scores),
        "precision": sum(precision_scores)
        / len(precision_scores),
        "recall": sum(recall_scores)
        / len(recall_scores),
        "mrr": mean_reciprocal_rank(evaluation_results),
    }

    if use_compression:
        result["average_compression_ratio"] = (
            sum(compression_ratios) / len(compression_ratios)
            if compression_ratios
            else 0.0
        )

        result["relevant_chunk_retention"] = (
            sum(relevant_chunk_retention)
            / len(relevant_chunk_retention)
            if relevant_chunk_retention
            else 0.0
        )

    return result


def print_summary(results, dataset):
    """Display retrieval and compression benchmark results."""

    k_values = {case["top_k"] for case in dataset}

    k_label = (
        str(next(iter(k_values)))
        if len(k_values) == 1
        else "Variable K"
    )

    summary = Table(title="RAG Retrieval Pipeline Comparison")

    columns = [
        "Metric",
        "Semantic",
        "Hybrid",
        "Hybrid + Reranker",
        "Multi-Query + Reranker",
        "HyDE Semantic",
        "Hybrid + Reranker + Compression",
    ]

    for column in columns:
        summary.add_column(
            column,
            justify="right" if column != "Metric" else "left",
        )

    metrics = [
        ("Precision@1", "precision_at_1"),
        (f"Precision@{k_label}", "precision"),
        (f"Recall@{k_label}", "recall"),
        ("MRR", "mrr"),
    ]

    strategies = [
        "semantic",
        "hybrid",
        "reranked",
        "multi_query_reranked",
        "hyde",
        "compressed",
    ]

    for label, key in metrics:
        values = [results[name][key] for name in strategies]

        if key == "mrr":
            formatted = [f"{value:.4f}" for value in values]
        else:
            formatted = [f"{value:.2%}" for value in values]

        summary.add_row(label, *formatted)

    console.print("\n")
    console.print(summary)

    if "compressed" in results:
        compression_table = Table(
            title="Contextual Compression Evaluation"
        )

        compression_table.add_column("Metric")
        compression_table.add_column("Result", justify="right")

        compression_table.add_row(
            "Average context retained",
            f"{results['compressed']['average_compression_ratio']:.2%}",
        )

        compression_table.add_row(
            "Average context reduction",
            f"{1 - results['compressed']['average_compression_ratio']:.2%}",
        )

        compression_table.add_row(
            "Relevant chunk retention",
            f"{results['compressed']['relevant_chunk_retention']:.2%}",
        )

        console.print(compression_table)


def evaluate():
    dataset = [
        case
        for case in load_dataset()
        if case.get("answerable", True)
    ]

    if not dataset:
        console.print("[red]Evaluation dataset is empty.[/red]")
        return

    db = SessionLocal()

    try:
        results = {}

        results["semantic"] = evaluate_strategy(
            db, dataset, semantic_search, "Semantic Search"
        )

        results["hybrid"] = evaluate_strategy(
            db, dataset, hybrid_search, "Hybrid Search"
        )

        results["reranked"] = evaluate_strategy(
            db,
            dataset,
            hybrid_search,
            "Hybrid + Cross-Encoder Reranking",
            use_reranker=True,
        )

        results["multi_query_reranked"] = evaluate_strategy(
            db,
            dataset,
            None,
            "Multi-Query + Hybrid + Cross-Encoder",
            use_reranker=True,
            use_multi_query=True,
        )

        results["hyde"] = evaluate_strategy(
            db,
            dataset,
            None,
            "HyDE Semantic Search",
            use_hyde=True,
        )

        results["compressed"] = evaluate_strategy(
            db,
            dataset,
            hybrid_search,
            "Hybrid + Cross-Encoder + Compression",
            use_reranker=True,
            use_compression=True,
        )

        print_summary(results, dataset)

    finally:
        db.close()


if __name__ == "__main__":
    evaluate()
