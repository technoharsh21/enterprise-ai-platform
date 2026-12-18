
import logging
from typing import Any

from google.genai import types

from app.services.llm.gemini import get_gemini_client
from app.core.config import GEMINI_MODEL
from app.agents.tool_definitions import invoice_tools
from app.tools.invoice_tools import get_invoice


# Configure logger for this module.
logger = logging.getLogger(__name__)


# Only functions registered here can be executed by the agent.
AVAILABLE_FUNCTIONS = {
    "get_invoice": get_invoice,
}


MAX_AGENT_ITERATIONS = 5


def execute_tool_call(function_call) -> dict[str, Any]:
    """
    Execute a function requested by Gemini.

    Returns the tool result or a structured error.
    """

    function_name = function_call.name
    arguments = dict(function_call.args or {})

    logger.info("Tool requested: %s", function_name)
    logger.info("Tool arguments: %s", arguments)

    function_to_call = AVAILABLE_FUNCTIONS.get(function_name)

    if function_to_call is None:
        logger.error("Unknown tool requested: %s", function_name)

        return {
            "success": False,
            "error": f"Unknown tool: {function_name}",
        }

    try:
        result = function_to_call(**arguments)

        logger.info("Tool execution successful: %s", function_name)
        logger.info("Tool result: %s", result)

        return result

    except Exception as exc:
        logger.exception("Tool execution failed: %s", function_name)

        return {
            "success": False,
            "error": str(exc),
        }


def ask_invoice_agent(question: str) -> str:
    """
    Execute the invoice agent workflow.

    The agent can request multiple tools and repeat
    the execution cycle until Gemini returns a final answer.
    """

    logger.info("=" * 60)
    logger.info("INVOICE AGENT STARTED")
    logger.info("User question: %s", question)

    client = get_gemini_client()

    # Maintain the conversation history between Gemini requests.
    contents = [
        types.Content(
            role="user",
            parts=[types.Part(text=question)],
        )
    ]

    for iteration in range(1, MAX_AGENT_ITERATIONS + 1):

        logger.info("Agent iteration: %s", iteration)

        try:
            # Step 1: Ask Gemini what to do next.
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    tools=invoice_tools,
                    temperature=0,
                ),
            )

        except Exception:
            logger.exception("Gemini request failed")
            raise

        logger.info("Gemini response received")

        # Step 2: Check whether Gemini requested any tools.
        function_calls = response.function_calls or []

        logger.info(
            "Number of function calls requested: %s",
            len(function_calls),
        )

        # No tool request means Gemini has generated its final answer.
        if not function_calls:

            final_answer = response.text or (
                "I couldn't generate an answer."
            )

            logger.info("Agent completed successfully")
            logger.info("Final answer: %s", final_answer)
            logger.info("=" * 60)

            return final_answer

        # Step 3: Preserve Gemini's function-call message.
        if not response.candidates:
            raise RuntimeError(
                "Gemini requested a function but returned no candidates."
            )

        model_content = response.candidates[0].content

        contents.append(model_content)

        # Step 4: Execute every requested function.
        function_response_parts = []

        for function_call in function_calls:

            logger.info(
                "Processing function call: %s",
                function_call.name,
            )

            tool_result = execute_tool_call(function_call)

            # Convert Python result into Gemini function response.
            function_response = types.Part.from_function_response(
                name=function_call.name,
                response={
                    "result": tool_result,
                },
            )

            function_response_parts.append(function_response)

        # Step 5: Send all tool results back to Gemini.
        contents.append(
            types.Content(
                role="user",
                parts=function_response_parts,
            )
        )

        logger.info(
            "Sent %s tool result(s) back to Gemini",
            len(function_response_parts),
        )

        # The loop continues.
        # Gemini can now generate an answer or request more tools.

    logger.warning(
        "Agent reached maximum iteration limit: %s",
        MAX_AGENT_ITERATIONS,
    )

    return (
        "The agent reached its maximum execution limit. "
        "Please try a simpler request."
    )

if __name__ == "__main__":
    question = input("Ask about an invoice: ")
    answer = ask_invoice_agent(question)
    print("\nAgent:", answer)