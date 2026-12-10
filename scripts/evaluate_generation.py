
import json
import re
from pathlib import Path

from rich.console import Console
from rich.table import Table

from app.db.session import SessionLocal
from app.services.rag import answer_question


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


def normalize_text(text):
    """Normalize text for simple fact matching."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())


def calculate_fact_coverage(expected_facts, generated_answer):
    """
    Calculate the percentage of expected facts found
    through normalized text matching.

    This is a baseline metric, not semantic evaluation.
    """
    if not expected_facts:
        return None, [], []

    normalized_answer = normalize_text(generated_answer)

    matched_facts = []
    missing_facts = []

    for fact in expected_facts:
        normalized_fact = normalize_text(fact)

        if normalized_fact in normalized_answer:
            matched_facts.append(fact)
        else:
            missing_facts.append(fact)

    coverage = len(matched_facts) / len(expected_facts)

    return coverage, matched_facts, missing_facts


def is_abstention(answer):
    """Check whether the generated answer indicates insufficient information."""
    normalized_answer = normalize_text(answer)

    return any(
        phrase in normalized_answer
        for phrase in ABSTENTION_PHRASES
    )


def evaluate():
    """Run generation evaluation against the actual RAG pipeline."""

    dataset = load_dataset()
    db = SessionLocal()

    answerable_cases = 0
    unanswerable_cases = 0
    correct_answerability = 0

    total_expected_facts = 0
    total_matched_facts = 0

    case_results = []

    try:
        for test_case in dataset:
            try:
                result = answer_question(
                    db=db,
                    question=test_case["question"],
                    owner_id=OWNER_ID,
                    top_k=test_case["top_k"],
                )

                answer = result["answer"]
                expected_facts = test_case.get("expected_facts", [])
                answerable = test_case.get("answerable", True)

                abstained = is_abstention(answer)

                if answerable:
                    answerable_cases += 1
                    answerability_correct = not abstained
                else:
                    unanswerable_cases += 1
                    answerability_correct = abstained

                if answerability_correct:
                    correct_answerability += 1

                coverage, matched, missing = calculate_fact_coverage(
                    expected_facts,
                    answer,
                )

                if answerable and coverage is not None:
                    total_expected_facts += len(expected_facts)
                    total_matched_facts += len(matched)

                case_results.append({
                    "id": test_case["id"],
                    "answerable": answerable,
                    "answerability_correct": answerability_correct,
                    "fact_coverage": coverage,
                    "matched_facts": matched,
                    "missing_facts": missing,
                    "answer": answer,
                })

                console.print(f"\n[bold cyan]{test_case['id']}[/bold cyan]")
                console.print(f"Question: {test_case['question']}")
                console.print(f"Generated answer: {answer}")

                if coverage is not None:
                    console.print(
                        f"Fact coverage: {coverage:.2%} "
                        f"({len(matched)}/{len(expected_facts)})"
                    )

                if missing:
                    console.print("[yellow]Missing facts:[/yellow]")
                    for fact in missing:
                        console.print(f"  - {fact}")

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
                console.print(
                    f"\n[bold red]{test_case['id']} failed:[/bold red] {exc}"
                )

    finally:
        db.close()

    console.print("\n[bold green]Generation Evaluation Summary[/bold green]")

    table = Table()
    table.add_column("Metric")
    table.add_column("Result", justify="right")

    total_cases = answerable_cases + unanswerable_cases

    answerability_accuracy = (
        correct_answerability / total_cases
        if total_cases
        else 0
    )

    overall_fact_coverage = (
        total_matched_facts / total_expected_facts
        if total_expected_facts
        else 0
    )

    table.add_row("Total successful cases", str(len(case_results)))
    table.add_row("Answerable cases", str(answerable_cases))
    table.add_row("Unanswerable cases", str(unanswerable_cases))
    table.add_row("Answerability accuracy", f"{answerability_accuracy:.2%}")
    table.add_row("Fact coverage", f"{overall_fact_coverage:.2%}")
    table.add_row(
        "Matched expected facts",
        f"{total_matched_facts}/{total_expected_facts}",
    )

    console.print(table)


if __name__ == "__main__":
    evaluate()
