
import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from app.db.session import SessionLocal
from app.services.rag import answer_question
from app.services.generation_judge import evaluate_generation_batch


console = Console()

DATASET_PATH = Path("tests/evaluation/rag_eval_dataset.json")
OWNER_ID = 2

ABSTENTION_PHRASES = (
    "i do not have enough information",
    "i don't have enough information",
    "not enough information",
    "could not find relevant information",
    "could not find sufficiently relevant information",
)


def load_dataset():
    """Load generation evaluation test cases."""
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def is_abstention(answer):
    """Check whether the generated answer indicates insufficient information."""
    normalized_answer = answer.lower()

    return any(
        phrase in normalized_answer
        for phrase in ABSTENTION_PHRASES
    )


def print_rag_010_context(result):
    """Print final retrieved context for debugging rag_010."""

    console.print(
        "\n[bold yellow]========== RAG_010 RETRIEVED CONTEXT ==========[/bold yellow]"
    )

    context_chunks = result.get("context", [])

    if not context_chunks:
        console.print(
            "[bold red]No context chunks were returned by the RAG pipeline.[/bold red]"
        )

    for index, chunk in enumerate(context_chunks, start=1):
        console.print(f"\n[bold cyan]Context chunk {index}[/bold cyan]")
        console.print(
            f"[bold]Document:[/bold] {chunk.get('document_name', 'Unknown')}"
        )
        console.print(
            f"[bold]Chunk index:[/bold] {chunk.get('chunk_index', 'Unknown')}"
        )
        console.print(
            f"[bold]Content:[/bold]\n{chunk.get('content', '')}"
        )

    console.print(
        "\n[bold yellow]========== END RAG_010 CONTEXT ==========[/bold yellow]"
    )


def evaluate():
    """Run generation evaluation against the actual RAG pipeline."""

    dataset = load_dataset()

    answerable_cases = 0
    unanswerable_cases = 0
    correct_answerability = 0

    case_results = []
    failed_cases = []
    judge_cases = []
    judge_results = []
    judge_failed = False

    db = SessionLocal()

    try:
        for test_case in dataset:
            try:
                result = answer_question(
                    db=db,
                    question=test_case["question"],
                    owner_id=OWNER_ID,
                    top_k=test_case["top_k"],
                )

                # Print diagnostic context for rag_010.
                if test_case["id"] == "rag_010":
                    print_rag_010_context(result)

                answer = result["answer"]
                expected_facts = test_case.get("expected_facts", [])
                answerable = test_case.get("answerable", True)

                # Evaluate answerability.
                abstained = is_abstention(answer)

                if answerable:
                    answerable_cases += 1
                    answerability_correct = not abstained
                else:
                    unanswerable_cases += 1
                    answerability_correct = abstained

                if answerability_correct:
                    correct_answerability += 1

                # Collect answerable cases for semantic evaluation.
                if answerable:
                    judge_cases.append({
                        "id": test_case["id"],
                        "expected_facts": expected_facts,
                        "answer": answer,
                        "context": result.get("context", []),
                    })

                case_results.append({
                    "id": test_case["id"],
                    "answerable": answerable,
                    "answerability_correct": answerability_correct,
                    "answer": answer,
                })

                console.print(
                    f"\n[bold cyan]{test_case['id']}[/bold cyan]"
                )
                console.print(f"Question: {test_case['question']}")
                console.print(f"Generated answer: {answer}")

                console.print(
                    f"Answerability: "
                    f"{'Correct' if answerability_correct else 'Incorrect'}"
                )

                console.print(
                    f"Retrieved sources: {len(result.get('sources', []))}"
                )
                console.print(
                    f"Retrieved context chunks: "
                    f"{len(result.get('context', []))}"
                )

            except Exception as exc:
                failed_cases.append({
                    "id": test_case["id"],
                    "error": str(exc),
                })

                console.print(
                    f"\n[bold red]{test_case['id']} failed:[/bold red] {exc}"
                )

    finally:
        db.close()

    # Run semantic generation evaluation.
    if judge_cases:
        console.print(
            "\n[bold cyan]Running LLM-as-a-Judge evaluation...[/bold cyan]"
        )

        try:
            judge_results = evaluate_generation_batch(judge_cases)

        except Exception as exc:
            judge_failed = True

            console.print(
                f"\n[bold red]Generation judge failed:[/bold red] {exc}"
            )
            console.print(
                "[yellow]RAG evaluation results are preserved. "
                "Only judge metrics are unavailable for this run.[/yellow]"
            )

    # Calculate semantic evaluation metrics.
    total_judged_facts = 0
    total_conveyed_facts = 0
    total_supported_facts = 0
    total_unsupported_claims = 0

    for judge_result in judge_results:
        fact_results = judge_result["fact_results"]

        total_judged_facts += len(fact_results)

        total_conveyed_facts += sum(
            fact["conveyed"] for fact in fact_results
        )

        total_supported_facts += sum(
            fact["supported"] for fact in fact_results
        )

        total_unsupported_claims += len(
            judge_result["unsupported_claims"]
        )

    semantic_fact_coverage = (
        total_conveyed_facts / total_judged_facts
        if total_judged_facts else 0
    )

    expected_fact_support_rate = (
        total_supported_facts / total_judged_facts
        if total_judged_facts else 0
    )

    # Print individual judge results.
    if judge_results:
        console.print(
            "\n[bold cyan]Semantic Evaluation Results[/bold cyan]"
        )

        for judge_result in judge_results:
            console.print(
                f"\n[bold]{judge_result['id']}[/bold]"
            )

            for fact in judge_result["fact_results"]:
                status = (
                    "[green]Conveyed[/green]"
                    if fact["conveyed"]
                    else "[red]Missing[/red]"
                )

                support = (
                    "[green]Supported[/green]"
                    if fact["supported"]
                    else "[red]Unsupported[/red]"
                )

                console.print(
                    f"Fact {fact['fact_index']}: "
                    f"{status} | {support}"
                )
                console.print(
                    f"Explanation: {fact['explanation']}"
                )

            if judge_result["unsupported_claims"]:
                console.print(
                    "[yellow]Unsupported claims:[/yellow]"
                )

                for claim in judge_result["unsupported_claims"]:
                    console.print(f"  - {claim}")

    # Generate final evaluation report.
    console.print(
        "\n[bold green]Generation Evaluation Summary[/bold green]"
    )

    table = Table()
    table.add_column("Metric")
    table.add_column("Result", justify="right")

    total_successful_cases = len(case_results)

    answerability_accuracy = (
        correct_answerability / total_successful_cases
        if total_successful_cases else 0
    )

    table.add_row("Total dataset cases", str(len(dataset)))
    table.add_row("Successful RAG cases", str(total_successful_cases))
    table.add_row("Failed RAG cases", str(len(failed_cases)))
    table.add_row("Answerable cases", str(answerable_cases))
    table.add_row("Unanswerable cases", str(unanswerable_cases))
    table.add_row(
        "Answerability accuracy",
        f"{answerability_accuracy:.2%}",
    )
    table.add_row("Judge cases evaluated", str(len(judge_results)))
    table.add_row(
        "Semantic fact coverage",
        f"{semantic_fact_coverage:.2%}",
    )
    table.add_row(
        "Expected-fact support rate",
        f"{expected_fact_support_rate:.2%}",
    )
    table.add_row(
        "Expected facts evaluated",
        str(total_judged_facts),
    )
    table.add_row(
        "Facts conveyed",
        f"{total_conveyed_facts}/{total_judged_facts}",
    )
    table.add_row(
        "Facts supported",
        f"{total_supported_facts}/{total_judged_facts}",
    )
    table.add_row(
        "Unsupported claims",
        str(total_unsupported_claims),
    )
    table.add_row(
        "Judge execution",
        "Failed" if judge_failed else "Completed",
    )

    console.print(table)

    if failed_cases:
        console.print("\n[bold red]Failed RAG Cases[/bold red]")

        for failed_case in failed_cases:
            console.print(
                f"{failed_case['id']}: {failed_case['error']}"
            )


if __name__ == "__main__":
    evaluate()
