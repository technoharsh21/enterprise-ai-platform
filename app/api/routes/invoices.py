
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_current_tenant
from app.db.session import get_db
from app.models.tenant import Tenant
from app.models.user import User

from app.schemas.invoice import (
    InvoiceCreate,
    InvoiceUpdate,
    InvoiceStatusUpdate,
    InvoiceResponse,
)

from app.services.invoice import (
    create_invoice,
    list_invoices,
    get_invoice,
    update_invoice,
    update_invoice_status,
    delete_invoice,
)


router = APIRouter(
    prefix="/api/tenants/{tenant_id}/invoices",
    tags=["Invoices"],
)


@router.post(
    "",
    response_model=InvoiceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create(
    payload: InvoiceCreate,
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return create_invoice(
            db, tenant.id, current_user, payload
        )

    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.get("", response_model=list[InvoiceResponse])
def list_all(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    invoice_status: Literal[
        "pending", "overdue", "paid", "cancelled"
    ] | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=100),
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return list_invoices(
            db=db,
            tenant_id=tenant.id,
            current_user=current_user,
            page=page,
            page_size=page_size,
            status=invoice_status,
            search=search,
        )

    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.get("/{invoice_id}", response_model=InvoiceResponse)
def get_one(
    invoice_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_invoice(
            db, tenant.id, current_user, invoice_id
        )

    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.patch("/{invoice_id}", response_model=InvoiceResponse)
def update(
    invoice_id: int,
    payload: InvoiceUpdate,
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return update_invoice(
            db, tenant.id, current_user, invoice_id, payload
        )

    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.patch(
    "/{invoice_id}/status",
    response_model=InvoiceResponse,
)
def change_status(
    invoice_id: int,
    payload: InvoiceStatusUpdate,
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return update_invoice_status(
            db=db,
            tenant_id=tenant.id,
            current_user=current_user,
            invoice_id=invoice_id,
            new_status=payload.status,
        )

    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.delete("/{invoice_id}")
def delete(
    invoice_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return delete_invoice(
            db, tenant.id, current_user, invoice_id
        )

    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
