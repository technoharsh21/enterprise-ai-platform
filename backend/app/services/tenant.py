
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.tenant import Tenant
from app.models.tenant_membership import TenantMembership
from app.models.user import User
from app.schemas.tenant import TenantCreate, TenantUpdate


def create_tenant(
    db: Session,
    tenant_data: TenantCreate,
    current_user: User,
) -> Tenant:

    existing_tenant = db.scalar(
        select(Tenant).where(
            Tenant.slug == tenant_data.slug
        )
    )

    if existing_tenant:
        raise ValueError("Tenant slug already exists")

    try:
        tenant = Tenant(
            name=tenant_data.name,
            slug=tenant_data.slug,
        )

        db.add(tenant)
        db.flush()

        membership = TenantMembership(
            user_id=current_user.id,
            tenant_id=tenant.id,
            role="owner",
        )

        db.add(membership)

        db.commit()
        db.refresh(tenant)

        return tenant

    except Exception:
        db.rollback()
        raise


def get_user_tenants(
    db: Session,
    current_user: User,
) -> list[Tenant]:

    statement = (
        select(Tenant)
        .join(
            TenantMembership,
            TenantMembership.tenant_id == Tenant.id
        )
        .where(
            TenantMembership.user_id == current_user.id,
            Tenant.is_active.is_(True),
        )
        .order_by(Tenant.id.desc())
    )

    return list(db.scalars(statement).all())


def get_user_tenant(
    db: Session,
    tenant_id: int,
    current_user: User,
) -> Tenant | None:

    statement = (
        select(Tenant)
        .join(
            TenantMembership,
            TenantMembership.tenant_id == Tenant.id
        )
        .where(
            Tenant.id == tenant_id,
            TenantMembership.user_id == current_user.id,
            Tenant.is_active.is_(True),
        )
    )

    return db.scalar(statement)


def update_tenant(
    db: Session,
    tenant_id: int,
    tenant_data: TenantUpdate,
    current_user: User,
) -> Tenant:

    tenant = get_user_tenant(db, tenant_id, current_user)

    if not tenant:
        raise LookupError("Tenant not found")

    membership = db.scalar(
        select(TenantMembership).where(
            TenantMembership.tenant_id == tenant_id,
            TenantMembership.user_id == current_user.id,
        )
    )

    if not membership or membership.role not in ("owner", "admin"):
        raise PermissionError("Insufficient permissions")

    updates = tenant_data.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(tenant, field, value)

    db.commit()
    db.refresh(tenant)

    return tenant
