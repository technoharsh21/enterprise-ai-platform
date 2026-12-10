
import logging

from app.services.llm.gemini import generate_text


logger = logging.getLogger(__name__)


QUERY_REWRITE_SYSTEM_INSTRUCTION = """
You are a query rewriting assistant for an enterprise knowledge platform.

Your task is to rewrite user questions into clear and effective
search queries for retrieving relevant information from documents.

Rules:
1. Preserve the original meaning and intent.
2. Do not answer the user's question.
3. Do not invent facts or assumptions.
4. Include important keywords and concepts from the original question.
5. Use terminology that is suitable for searching enterprise documents.
6. Return only the rewritten query.
7. Do not include explanations, labels, or quotation marks.
"""


def rewrite_query(question: str) -> str:
    """Rewrite a user question to improve document retrieval."""

    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    original_question = question.strip()

    prompt = f"""
Rewrite the following question into an effective search query.

Original question:
{original_question}

Rewritten search query:
"""

    try:
        rewritten_query = generate_text(
            prompt=prompt,
            system_instruction=QUERY_REWRITE_SYSTEM_INSTRUCTION,
            temperature=0.0,
            max_output_tokens=256,
        )

        if not rewritten_query or not rewritten_query.strip():
            logger.warning(
                "Query rewriting returned an empty result. "
                "Using original question."
            )
            return original_question

        rewritten_query = rewritten_query.strip().strip('"').strip("'")

        logger.info("Query rewriting completed successfully")

        return rewritten_query or original_question

    except Exception:
        logger.exception(
            "Query rewriting failed. Using original question."
        )
        return original_question
