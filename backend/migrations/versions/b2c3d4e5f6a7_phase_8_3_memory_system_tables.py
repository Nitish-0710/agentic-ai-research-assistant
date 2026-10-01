"""Phase 8.3 – Add memory system tables.

Creates the memory tables required for Phase 8.3:
  - project_memories
  - conversation_memories

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-10-01 10:00:00.000000+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b2c3d4e5f6a7"
down_revision: str | None = "a1b2c3d4e5f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # ------------------------------------------------------------------ #
    # project_memories                                                   #
    # ------------------------------------------------------------------ #
    op.create_table(
        "project_memories",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("key", sa.String(length=255), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "category", sa.String(length=50), nullable=False, server_default="GENERAL"
        ),
        sa.Column(
            "status", sa.String(length=50), nullable=False, server_default="ACTIVE"
        ),
        sa.Column("metadata_json", sa.Text(), nullable=True),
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
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "workspace_id",
            "key",
            name="uq_project_memories_workspace_key",
        ),
    )
    op.create_index(
        op.f("ix_project_memories_workspace_id"),
        "project_memories",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_project_memories_key"),
        "project_memories",
        ["key"],
        unique=False,
    )
    op.create_index(
        op.f("ix_project_memories_category"),
        "project_memories",
        ["category"],
        unique=False,
    )
    op.create_index(
        op.f("ix_project_memories_status"),
        "project_memories",
        ["status"],
        unique=False,
    )

    # ------------------------------------------------------------------ #
    # conversation_memories                                              #
    # ------------------------------------------------------------------ #
    op.create_table(
        "conversation_memories",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("workflow_id", sa.UUID(), nullable=True),
        sa.Column("conversation_id", sa.String(length=255), nullable=False),
        sa.Column(
            "sender", sa.String(length=50), nullable=False, server_default="USER"
        ),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("turn_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "status", sa.String(length=50), nullable=False, server_default="ACTIVE"
        ),
        sa.Column("metadata_json", sa.Text(), nullable=True),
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
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["workflow_id"],
            ["workflows.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_conversation_memories_workspace_id"),
        "conversation_memories",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_conversation_memories_workflow_id"),
        "conversation_memories",
        ["workflow_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_conversation_memories_conversation_id"),
        "conversation_memories",
        ["conversation_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_conversation_memories_sender"),
        "conversation_memories",
        ["sender"],
        unique=False,
    )
    op.create_index(
        op.f("ix_conversation_memories_status"),
        "conversation_memories",
        ["status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_conversation_memories_status"), table_name="conversation_memories"
    )
    op.drop_index(
        op.f("ix_conversation_memories_sender"), table_name="conversation_memories"
    )
    op.drop_index(
        op.f("ix_conversation_memories_conversation_id"),
        table_name="conversation_memories",
    )
    op.drop_index(
        op.f("ix_conversation_memories_workflow_id"),
        table_name="conversation_memories",
    )
    op.drop_index(
        op.f("ix_conversation_memories_workspace_id"),
        table_name="conversation_memories",
    )
    op.drop_table("conversation_memories")

    op.drop_index(op.f("ix_project_memories_status"), table_name="project_memories")
    op.drop_index(op.f("ix_project_memories_category"), table_name="project_memories")
    op.drop_index(op.f("ix_project_memories_key"), table_name="project_memories")
    op.drop_index(
        op.f("ix_project_memories_workspace_id"), table_name="project_memories"
    )
    op.drop_table("project_memories")
