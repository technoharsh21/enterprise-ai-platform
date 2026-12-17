from google.genai import types


get_invoice_declaration = types.FunctionDeclaration(
    name="get_invoice",
    description=(
        "Retrieve invoice details using its unique invoice ID. "
        "Returns customer name, invoice amount, currency, and payment status. "
        "Use this when the user asks about a specific invoice."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "invoice_id": types.Schema(
                type=types.Type.INTEGER,
                description="The unique ID of the invoice.",
            )
        },
        required=["invoice_id"],
    ),
)


invoice_tools = [
    types.Tool(
        function_declarations=[get_invoice_declaration]
    )
]