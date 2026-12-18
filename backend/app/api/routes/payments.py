
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_tenant, get_current_user
from app.db.session import get_db
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.payment_approval import (
    PaymentActionResponse,
    PaymentExecutionResponse,
    PaymentListResponse,
    PaymentRequestCreate,
    PaymentApprovalResponse,
)
from app.services import payment_approval as payment_service


router = APIRouter(
    prefix="/api/tenants/{tenant_id}/payments",
    tags=["Payments"],
)


@router.post(
    "",
    response_model=PaymentApprovalResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_payment_request(
    payload: PaymentRequestCreate,
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return payment_service.request_payment(
        db=db,
        tenant_id=tenant.id,
        user_id=current_user.id,
        invoice_id=payload.invoice_id,
    )


@router.get(
    "",
    response_model=PaymentListResponse,
)
def get_payment_requests(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = payment_service.list_payment_requests(
        db=db,
        tenant_id=tenant.id,
        user_id=current_user.id,
        limit=limit,
        offset=offset,
    )

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post(
    "/{approval_id}/approve",
    response_model=PaymentActionResponse,
)
def approve_payment_request(
    approval_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    approval = payment_service.approve_payment(
        db=db,
        tenant_id=tenant.id,
        approval_id=approval_id,
        actor_id=current_user.id,
    )

    return {
        "message": "Payment request approved.",
        "approval": approval,
    }


@router.post(
    "/{approval_id}/reject",
    response_model=PaymentActionResponse,
)
def reject_payment_request(
    approval_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    approval = payment_service.reject_payment(
        db=db,
        tenant_id=tenant.id,
        approval_id=approval_id,
        actor_id=current_user.id,
    )

    return {
        "message": "Payment request rejected.",
        "approval": approval,
    }


@router.post(
    "/{approval_id}/execute",
    response_model=PaymentExecutionResponse,
)
def execute_payment_request(
    approval_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    approval = payment_service.execute_simulated_payment(
        db=db,
        tenant_id=tenant.id,
        approval_id=approval_id,
        actor_id=current_user.id,
    )

    return {
        "message": "Simulated payment executed successfully.",
        "approval": approval,
        "invoice_status": "paid",
    }
