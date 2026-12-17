
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_current_user,
    get_current_tenant,
)
from app.db.session import get_db
from app.models.user import User
from app.models.tenant import Tenant
from app.schemas.tenant_membership import (
    TenantMemberCreate,
    TenantMemberUpdate,
    TenantMemberResponse,
)
from app.services.tenant_membership import (
    add_tenant_member,
    list_tenant_members,
    update_tenant_member,
    remove_tenant_member,
)


router = APIRouter(
    prefix="/api/tenants/{tenant_id}/members",
    tags=["Tenant Members"],
)


@router.post(
    "",
    response_model=TenantMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_member(
    payload: TenantMemberCreate,
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return add_tenant_member(
            db=db,
            tenant_id=tenant.id,
            current_user=current_user,
            email=payload.email,
            role=payload.role,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.get(
    "",
    response_model=list[TenantMemberResponse],
)
def get_members(
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return list_tenant_members(
            db=db,
            tenant_id=tenant.id,
            current_user=current_user,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.patch(
    "/{user_id}",
    response_model=TenantMemberResponse,
)
def change_member_role(
    user_id: int,
    payload: TenantMemberUpdate,
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return update_tenant_member(
            db=db,
            tenant_id=tenant.id,
            current_user=current_user,
            target_user_id=user_id,
            role=payload.role,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.delete("/{user_id}")
def delete_member(
    user_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return remove_tenant_member(
            db=db,
            tenant_id=tenant.id,
            current_user=current_user,
            target_user_id=user_id,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
