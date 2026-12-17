
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.tenant_membership import TenantMembership


def _get_actor_membership(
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
    membership = _get_actor_membership(
        db, tenant_id, current_user
    )

    if membership.role not in ("owner", "admin"):
        raise PermissionError(
            "Only tenant owners and admins can manage members."
        )

    return membership


def list_tenant_members(
    db: Session,
    tenant_id: int,
    current_user: User,
):
    _require_manager(db, tenant_id, current_user)

    statement = (
        select(TenantMembership, User)
        .join(User, User.id == TenantMembership.user_id)
        .where(TenantMembership.tenant_id == tenant_id)
        .order_by(TenantMembership.created_at.asc())
    )

    rows = db.execute(statement).all()

    return [
        {
            "user_id": membership.user_id,
            "email": user.email,
            "role": membership.role,
            "created_at": membership.created_at,
        }
        for membership, user in rows
    ]


def add_tenant_member(
    db: Session,
    tenant_id: int,
    current_user: User,
    email: str,
    role: str = "member",
):
    _require_manager(db, tenant_id, current_user)

    normalized_email = email.strip().lower()

    user_statement = select(User).where(
        func.lower(User.email) == normalized_email,
        User.is_active.is_(True),
    )

    target_user = db.scalar(user_statement)

    if target_user is None:
        raise LookupError("Active user not found.")

    existing_statement = select(TenantMembership).where(
        TenantMembership.tenant_id == tenant_id,
        TenantMembership.user_id == target_user.id,
    )

    if db.scalar(existing_statement) is not None:
        raise ValueError("User is already a member of this tenant.")

    membership = TenantMembership(
        user_id=target_user.id,
        tenant_id=tenant_id,
        role=role,
    )

    try:
        db.add(membership)
        db.commit()
        db.refresh(membership)

    except IntegrityError:
        db.rollback()
        raise ValueError(
            "Membership already exists or violates a database constraint."
        )

    except Exception:
        db.rollback()
        raise

    return {
        "user_id": target_user.id,
        "email": target_user.email,
        "role": membership.role,
        "created_at": membership.created_at,
    }


def update_tenant_member(
    db: Session,
    tenant_id: int,
    current_user: User,
    target_user_id: int,
    role: str,
):
    actor_membership = _require_manager(
        db, tenant_id, current_user
    )

    statement = select(TenantMembership).where(
        TenantMembership.tenant_id == tenant_id,
        TenantMembership.user_id == target_user_id,
    )

    target_membership = db.scalar(statement)

    if target_membership is None:
        raise LookupError("Tenant member not found.")

    if target_membership.role == "owner":
        raise PermissionError(
            "Owner role cannot be changed through this endpoint."
        )

    if actor_membership.role == "admin" and role == "admin":
        # Admins may assign admin to members, but cannot change
        # an existing owner's role. Owner transfer is separate.
        pass

    target_membership.role = role

    try:
        db.commit()
        db.refresh(target_membership)

    except Exception:
        db.rollback()
        raise

    target_user = db.get(User, target_user_id)

    return {
        "user_id": target_user.id,
        "email": target_user.email,
        "role": target_membership.role,
        "created_at": target_membership.created_at,
    }


def remove_tenant_member(
    db: Session,
    tenant_id: int,
    current_user: User,
    target_user_id: int,
):
    _require_manager(db, tenant_id, current_user)

    statement = select(TenantMembership).where(
        TenantMembership.tenant_id == tenant_id,
        TenantMembership.user_id == target_user_id,
    )

    target_membership = db.scalar(statement)

    if target_membership is None:
        raise LookupError("Tenant member not found.")

    if target_membership.role == "owner":
        raise PermissionError(
            "The tenant owner cannot be removed."
        )

    try:
        db.delete(target_membership)
        db.commit()

    except Exception:
        db.rollback()
        raise

    return {"message": "Tenant member removed successfully."}
