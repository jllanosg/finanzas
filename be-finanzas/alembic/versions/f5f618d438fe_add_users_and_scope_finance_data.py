"""add users and scope finance data

Revision ID: f5f618d438fe
Revises: 775fdad52aa4
Create Date: 2026-11-20 17:12:24.807259

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f5f618d438fe"
down_revision: str | Sequence[str] | None = "775fdad52aa4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEMO_EMAIL = "jamie@quesito.app"
DEMO_PASSWORD_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$OzAUXo8htUG++MdZFtf7xA"
    "$+dn23KadKVmNgKHfkMHq+fiWu6XIANwxFPlx/NNnUeI"
)


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("avatar_color", sa.String(length=7), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    op.execute(
        sa.text(
            "INSERT INTO users "
            "(email, full_name, password_hash, avatar_color, is_active) "
            f"VALUES ('{DEMO_EMAIL}', 'Jamie Davis', '{DEMO_PASSWORD_HASH}', '#c5e6b4', true)"
        )
    )

    for table in ("accounts", "categories", "transactions", "budgets"):
        op.add_column(table, sa.Column("user_id", sa.Integer(), nullable=True))
        op.execute(
            sa.text(
                f"UPDATE {table} SET user_id = "
                f"(SELECT id FROM users WHERE email = '{DEMO_EMAIL}')"
            )
        )
        op.alter_column(table, "user_id", existing_type=sa.Integer(), nullable=False)
        op.create_index(op.f(f"ix_{table}_user_id"), table, ["user_id"], unique=False)

    op.create_foreign_key(
        "fk_accounts_user_id_users",
        "accounts",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_categories_user_id_users",
        "categories",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_transactions_user_id_users",
        "transactions",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_budgets_user_id_users",
        "budgets",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.drop_constraint("categories_name_key", "categories", type_="unique")
    op.create_unique_constraint(
        "uq_categories_user_name",
        "categories",
        ["user_id", "name"],
    )

    op.drop_constraint("uq_budgets_category_month_currency", "budgets", type_="unique")
    op.create_unique_constraint(
        "uq_budgets_user_category_month_currency",
        "budgets",
        ["user_id", "category_id", "month", "currency"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_budgets_user_category_month_currency",
        "budgets",
        type_="unique",
    )
    op.create_unique_constraint(
        "uq_budgets_category_month_currency",
        "budgets",
        ["category_id", "month", "currency"],
    )
    op.drop_constraint("uq_categories_user_name", "categories", type_="unique")
    op.create_unique_constraint("categories_name_key", "categories", ["name"])

    op.drop_constraint("fk_budgets_user_id_users", "budgets", type_="foreignkey")
    op.drop_constraint(
        "fk_transactions_user_id_users",
        "transactions",
        type_="foreignkey",
    )
    op.drop_constraint("fk_categories_user_id_users", "categories", type_="foreignkey")
    op.drop_constraint("fk_accounts_user_id_users", "accounts", type_="foreignkey")

    for table in ("accounts", "categories", "transactions", "budgets"):
        op.drop_index(op.f(f"ix_{table}_user_id"), table_name=table)
        op.drop_column(table, "user_id")

    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")
