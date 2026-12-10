
import logging

from app.services.llm.gemini import generate_text

logger = logging.getLogger(__name__)

HYDE_SYSTEM_INSTRUCTION = """
You are a hypothetical document generator for an enterprise
knowledge retrieval system.

Your task is to generate a hypothetical passage that could
directly answer the user's question.

Rules:
1. Write a realistic, informative document passage.
2. Use terminology likely to appear in enterprise documents.
3. Preserve the intent of the original question.
4. Do not mention that the passage is hypothetical.
5. Do not include explanations about your generation process.
6. Do not invent specific company policies, names, dates,
   or numerical values unless they are provided in the question.
7. Return only the hypothetical passage.
"""


def generate_hypothetical_document(question: str) -> str:
    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    prompt = f"""
Generate a hypothetical document passage that could answer
the following question.

Question:
{question.strip()}

Hypothetical document passage:
"""

    try:
        response = generate_text(
            prompt=prompt,
            system_instruction=HYDE_SYSTEM_INSTRUCTION,
            temperature=0.2,
            max_output_tokens=512,
        )

        if not response or not response.strip():
            logger.warning(
                "HyDE generation returned an empty response."
            )
            return question.strip()

        hypothetical_document = response.strip()

        logger.info("HyDE hypothetical document generated successfully")

        return hypothetical_document

    except Exception:
        logger.exception(
            "HyDE generation failed. Falling back to original question."
        )
        return question.strip()
