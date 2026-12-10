
import logging

from app.services.llm.gemini import generate_text


logger = logging.getLogger(__name__)


DEFAULT_QUERY_COUNT = 3


MULTI_QUERY_SYSTEM_INSTRUCTION = """
You are a search query generation assistant for an enterprise
knowledge platform.

Your task is to generate alternative search queries that help
retrieve relevant information from enterprise documents.

Rules:
1. Preserve the original question's meaning and intent.
2. Generate different search perspectives, not simple duplicates.
3. Include important keywords and concepts.
4. Do not answer the original question.
5. Do not invent facts or assumptions.
6. Generate exactly the requested number of queries.
7. Return only the queries, one per line.
8. Do not include numbering, explanations, labels, or quotation marks.
"""


def generate_queries(
    question: str,
    query_count: int = DEFAULT_QUERY_COUNT,
) -> list[str]:
    """Generate alternative search queries using Gemini."""

    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    if query_count <= 0:
        raise ValueError("query_count must be greater than zero")

    original_question = question.strip()

    prompt = f"""
Generate exactly {query_count} alternative search queries
for the following question.

Original question:
{original_question}

Alternative search queries:
"""

    try:
        response = generate_text(
            prompt=prompt,
            system_instruction=MULTI_QUERY_SYSTEM_INSTRUCTION,
            temperature=0.2,
            max_output_tokens=512,
        )

        if not response or not response.strip():
            logger.warning(
                "Multi-query generation returned an empty response. "
                "Using original question."
            )
            return [original_question]

        queries = [
            line.strip().lstrip("-* ").strip().strip('"').strip("'")
            for line in response.splitlines()
            if line.strip()
        ]

        # Remove duplicate queries while preserving order.
        unique_queries = list(dict.fromkeys(queries))

        if not unique_queries:
            return [original_question]

        logger.info(
            "Multi-query generation completed | generated=%s",
            len(unique_queries),
        )

        return unique_queries

    except Exception:
        logger.exception(
            "Multi-query generation failed. Using original question."
        )
        return [original_question]
