
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.invoice import Invoice
from app.models.payment_approval import PaymentApproval
from app.models.tenant_membership import TenantMembership


def _get_membership(
    db: Session,
    tenant_id: int,
    user_id: int,
) -> TenantMembership:
    membership = db.scalar(
        select(TenantMembership).where(
            TenantMembership.tenant_id == tenant_id,
            TenantMembership.user_id == user_id,
        )
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this tenant.",
        )

    return membership


def _require_admin(
    db: Session,
    tenant_id: int,
    user_id: int,
) -> TenantMembership:
    membership = _get_membership(db, tenant_id, user_id)

    if membership.role not in {"owner", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only tenant owners and admins can perform this action.",
        )

    return membership


def _get_invoice_for_update(
    db: Session,
    tenant_id: int,
    invoice_id: int,
) -> Invoice:
    invoice = db.scalar(
        select(Invoice)
        .where(
            Invoice.id == invoice_id,
            Invoice.tenant_id == tenant_id,
        )
        .with_for_update()
    )

    if invoice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found.",
        )

    return invoice


def _get_approval_for_update(
    db: Session,
    tenant_id: int,
    approval_id: int,
) -> PaymentApproval:
    approval = db.scalar(
        select(PaymentApproval)
        .where(
            PaymentApproval.id == approval_id,
            PaymentApproval.tenant_id == tenant_id,
        )
        .with_for_update()
    )

    if approval is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment approval not found.",
        )

    return approval


def request_payment(
    db: Session,
    tenant_id: int,
    user_id: int,
    invoice_id: int,
) -> PaymentApproval:
    _get_membership(db, tenant_id, user_id)

    try:
        # Lock the invoice so concurrent payment requests cannot
        # create multiple active approvals for the same invoice.
        invoice = _get_invoice_for_update(
            db,
            tenant_id,
            invoice_id,
        )

        if invoice.status not in {"pending", "overdue"}:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot request payment for an invoice with status '{invoice.status}'.",
            )

        existing = db.scalar(
            select(PaymentApproval.id).where(
                PaymentApproval.tenant_id == tenant_id,
                PaymentApproval.invoice_id == invoice_id,
                PaymentApproval.status.in_(["pending", "approved"]),
            )
        )

        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An active payment request already exists for this invoice.",
            )

        approval = PaymentApproval(
            tenant_id=tenant_id,
            invoice_id=invoice.id,
            requested_by=user_id,
            amount=Decimal(str(invoice.amount)),
            currency=invoice.currency,
            status="pending",
            idempotency_key=str(uuid4()),
        )

        db.add(approval)
        db.commit()
        db.refresh(approval)

        return approval

    except Exception:
        db.rollback()
        raise


def list_payment_requests(
    db: Session,
    tenant_id: int,
    user_id: int,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[PaymentApproval], int]:
    _get_membership(db, tenant_id, user_id)

    filters = [PaymentApproval.tenant_id == tenant_id]

    total = db.scalar(
        select(func.count(PaymentApproval.id)).where(*filters)
    ) or 0

    items = list(
        db.scalars(
            select(PaymentApproval)
            .where(*filters)
            .order_by(PaymentApproval.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )

    return items, total


def approve_payment(
    db: Session,
    tenant_id: int,
    approval_id: int,
    actor_id: int,
) -> PaymentApproval:
    _require_admin(db, tenant_id, actor_id)

    try:
        approval = _get_approval_for_update(
            db,
            tenant_id,
            approval_id,
        )

        if approval.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only pending payment requests can be approved.",
            )

        if approval.requested_by == actor_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot approve your own payment request.",
            )

        invoice = _get_invoice_for_update(
            db,
            tenant_id,
            approval.invoice_id,
        )

        if invoice.status not in {"pending", "overdue"}:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The invoice is no longer eligible for payment.",
            )

        if (
            Decimal(str(invoice.amount)) != approval.amount
            or invoice.currency != approval.currency
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Invoice amount or currency changed after the payment request.",
            )

        approval.status = "approved"
        approval.approved_by = actor_id
        approval.approved_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(approval)

        return approval

    except Exception:
        db.rollback()
        raise


def reject_payment(
    db: Session,
    tenant_id: int,
    approval_id: int,
    actor_id: int,
) -> PaymentApproval:
    _require_admin(db, tenant_id, actor_id)

    try:
        approval = _get_approval_for_update(
            db,
            tenant_id,
            approval_id,
        )

        if approval.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only pending payment requests can be rejected.",
            )

        if approval.requested_by == actor_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot reject your own payment request.",
            )

        approval.status = "rejected"

        db.commit()
        db.refresh(approval)

        return approval

    except Exception:
        db.rollback()
        raise


def execute_simulated_payment(
    db: Session,
    tenant_id: int,
    approval_id: int,
    actor_id: int,
) -> PaymentApproval:
    _require_admin(db, tenant_id, actor_id)

    try:
        approval = _get_approval_for_update(
            db,
            tenant_id,
            approval_id,
        )

        if approval.status == "executed":
            # Idempotent retry: do not execute the payment again.
            return approval

        if approval.status != "approved":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only approved payment requests can be executed.",
            )

        invoice = _get_invoice_for_update(
            db,
            tenant_id,
            approval.invoice_id,
        )

        if invoice.status not in {"pending", "overdue"}:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Invoice is no longer eligible for payment.",
            )

        if (
            Decimal(str(invoice.amount)) != approval.amount
            or invoice.currency != approval.currency
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Invoice amount or currency changed after approval.",
            )

        # Simulated payment execution.
        # No external payment provider is contacted.
        approval.status = "executed"
        approval.executed_at = datetime.now(timezone.utc)
        invoice.status = "paid"

        db.commit()
        db.refresh(approval)

        return approval

    except Exception:
        db.rollback()
        raise
