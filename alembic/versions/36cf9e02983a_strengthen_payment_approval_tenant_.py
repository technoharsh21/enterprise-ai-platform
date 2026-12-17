
"""Strengthen payment approval tenant integrity.

Revision ID: 36cf9e02983a
Revises: 407dbeb07702
"""

from alembic import op
import sqlalchemy as sa


revision = "36cf9e02983a"
down_revision = "407dbeb07702"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add tenant_id as nullable first so existing records can be
    # populated from their corresponding invoice.
    op.add_column(
        "payment_approvals",
        sa.Column("tenant_id", sa.Integer(), nullable=True),
    )

    connection = op.get_bind()

    connection.execute(
        sa.text("""
            UPDATE payment_approvals AS pa
            SET tenant_id = i.tenant_id
            FROM invoices AS i
            WHERE pa.invoice_id = i.id
              AND pa.tenant_id IS NULL
        """)
    )

    orphan_count = connection.execute(
        sa.text("""
            SELECT COUNT(*)
            FROM payment_approvals
            WHERE tenant_id IS NULL
        """)
    ).scalar_one()

    if orphan_count:
        raise RuntimeError(
            f"{orphan_count} payment approval record(s) could not "
            "be associated with an invoice. Migration aborted."
        )

    op.alter_column(
        "payment_approvals",
        "tenant_id",
        existing_type=sa.Integer(),
        nullable=False,
    )

    op.create_foreign_key(
        "fk_payment_approvals_tenant_id_tenants",
        "payment_approvals",
        "tenants",
        ["tenant_id"],
        ["id"],
    )

    op.create_foreign_key(
        "fk_payment_approvals_invoice_id_invoices",
        "payment_approvals",
        "invoices",
        ["invoice_id"],
        ["id"],
    )

    op.create_index(
        "ix_payment_approvals_tenant_id",
        "payment_approvals",
        ["tenant_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_payment_approvals_tenant_id",
        table_name="payment_approvals",
    )

    op.drop_constraint(
        "fk_payment_approvals_invoice_id_invoices",
        "payment_approvals",
        type_="foreignkey",
    )

    op.drop_constraint(
        "fk_payment_approvals_tenant_id_tenants",
        "payment_approvals",
        type_="foreignkey",
    )

    op.drop_column("payment_approvals", "tenant_id")
