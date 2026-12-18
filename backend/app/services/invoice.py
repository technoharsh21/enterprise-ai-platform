
from datetime import date

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.invoice import Invoice
from app.models.payment_approval import PaymentApproval
from app.models.tenant_membership import TenantMembership
from app.models.user import User
from app.schemas.invoice import InvoiceCreate, InvoiceUpdate


def _get_membership(
    db: Session,
    tenant_id: int,
    current_user: User,
) -> TenantMembership:
    statement = select(TenantMembership).where(
        TenantMembership.tenant_id == tenant_id,
        TenantMembership.user_id == current_user.id,
    )

    membership = db.scalar(statement)

    if membership is None:
        raise PermissionError("You are not a member of this tenant.")

    return membership


def _require_manager(
    db: Session,
    tenant_id: int,
    current_user: User,
) -> TenantMembership:
    membership = _get_membership(db, tenant_id, current_user)

    if membership.role not in ("owner", "admin"):
        raise PermissionError(
            "Only tenant owners and admins can modify invoices."
        )

    return membership


def _get_invoice(
    db: Session,
    tenant_id: int,
    invoice_id: int,
) -> Invoice:
    statement = select(Invoice).where(
        Invoice.id == invoice_id,
        Invoice.tenant_id == tenant_id,
    )

    invoice = db.scalar(statement)

    if invoice is None:
        raise LookupError("Invoice not found.")

    return invoice


def _has_payment_approval(
    db: Session,
    invoice_id: int,
) -> bool:
    statement = (
        select(PaymentApproval.id)
        .where(PaymentApproval.invoice_id == invoice_id)
        .limit(1)
    )

    return db.scalar(statement) is not None


def create_invoice(
    db: Session,
    tenant_id: int,
    current_user: User,
    payload: InvoiceCreate,
) -> Invoice:
    _require_manager(db, tenant_id, current_user)

    invoice = Invoice(
        tenant_id=tenant_id,
        invoice_number=payload.invoice_number,
        customer_name=payload.customer_name,
        amount=payload.amount,
        currency=payload.currency,
        due_date=payload.due_date,
        status="pending",
    )

    try:
        db.add(invoice)
        db.commit()
        db.refresh(invoice)
        return invoice

    except IntegrityError:
        db.rollback()
        raise ValueError(
            "An invoice with this number already exists in this tenant."
        )

    except Exception:
        db.rollback()
        raise


def list_invoices(
    db: Session,
    tenant_id: int,
    current_user: User,
    page: int = 1,
    page_size: int = 20,
    status: str | None = None,
    search: str | None = None,
) -> list[Invoice]:
    _get_membership(db, tenant_id, current_user)

    statement = select(Invoice).where(
        Invoice.tenant_id == tenant_id
    )

    if status:
        statement = statement.where(Invoice.status == status)

    if search:
        term = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                Invoice.invoice_number.ilike(term),
                Invoice.customer_name.ilike(term),
            )
        )

    statement = (
        statement
        .order_by(Invoice.created_at.desc(), Invoice.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    return list(db.scalars(statement).all())


def get_invoice(
    db: Session,
    tenant_id: int,
    current_user: User,
    invoice_id: int,
) -> Invoice:
    _get_membership(db, tenant_id, current_user)

    return _get_invoice(db, tenant_id, invoice_id)


def update_invoice(
    db: Session,
    tenant_id: int,
    current_user: User,
    invoice_id: int,
    payload: InvoiceUpdate,
) -> Invoice:
    _require_manager(db, tenant_id, current_user)

    invoice = _get_invoice(db, tenant_id, invoice_id)

    if invoice.status in ("paid", "cancelled"):
        raise ValueError(
            "Paid or cancelled invoices cannot be modified."
        )

    if _has_payment_approval(db, invoice.id):
        raise ValueError(
            "Invoice details cannot be changed after a payment "
            "approval has been created."
        )

    updates = payload.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(invoice, field, value)

    try:
        db.commit()
        db.refresh(invoice)
        return invoice

    except IntegrityError:
        db.rollback()
        raise ValueError(
            "An invoice with this number already exists in this tenant."
        )

    except Exception:
        db.rollback()
        raise


def update_invoice_status(
    db: Session,
    tenant_id: int,
    current_user: User,
    invoice_id: int,
    new_status: str,
) -> Invoice:
    _require_manager(db, tenant_id, current_user)

    invoice = _get_invoice(db, tenant_id, invoice_id)

    if invoice.status in ("paid", "cancelled"):
        raise ValueError(
            "This invoice is already in a final state."
        )

    if _has_payment_approval(db, invoice.id):
        raise ValueError(
            "Invoice status cannot be changed while a payment "
            "approval record exists."
        )

    if new_status == "overdue":
        if invoice.status != "pending":
            raise ValueError(
                "Only pending invoices can become overdue."
            )

        if invoice.due_date is None or invoice.due_date >= date.today():
            raise ValueError(
                "An invoice can become overdue only after its due date."
            )

    elif new_status == "cancelled":
        if invoice.status not in ("pending", "overdue"):
            raise ValueError("This invoice cannot be cancelled.")

    else:
        raise ValueError("Unsupported invoice status transition.")

    invoice.status = new_status

    try:
        db.commit()
        db.refresh(invoice)
        return invoice

    except Exception:
        db.rollback()
        raise


def delete_invoice(
    db: Session,
    tenant_id: int,
    current_user: User,
    invoice_id: int,
):
    _require_manager(db, tenant_id, current_user)

    invoice = _get_invoice(db, tenant_id, invoice_id)

    if invoice.status == "paid":
        raise ValueError("Paid invoices cannot be deleted.")

    if _has_payment_approval(db, invoice.id):
        raise ValueError(
            "This invoice has payment approval records and cannot be deleted."
        )

    try:
        db.delete(invoice)
        db.commit()

        return {"message": "Invoice deleted successfully."}

    except Exception:
        db.rollback()
        raise
