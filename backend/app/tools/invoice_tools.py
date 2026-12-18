
# Temporary sample invoice data.
# Later, we will replace this with PostgreSQL queries.

SAMPLE_INVOICES = [
    {
        "invoice_id": 101,
        "customer": "ABC Construction",
        "amount": 50000,
        "currency": "INR",
        "status": "overdue",
    },
    {
        "invoice_id": 102,
        "customer": "XYZ Developers",
        "amount": 75000,
        "currency": "INR",
        "status": "paid",
    },
    {
        "invoice_id": 103,
        "customer": "Global Infra",
        "amount": 35000,
        "currency": "INR",
        "status": "pending",
    },
]


def get_invoice(invoice_id: int) -> dict:
    """
    Retrieve invoice details using an invoice ID.

    Args:
        invoice_id: Unique invoice identifier.

    Returns:
        Invoice details if found, otherwise an error.
    """

    for invoice in SAMPLE_INVOICES:
        if invoice["invoice_id"] == invoice_id:
            return {
                "success": True,
                "invoice": invoice,
            }

    return {
        "success": False,
        "error": f"Invoice {invoice_id} was not found.",
    }
