from __future__ import annotations

import datetime
from typing import Literal

from sqlalchemy import CheckConstraint
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import Index
from sqlalchemy import String
from sqlalchemy import text
from sqlmodel import Field
from sqlmodel import SQLModel


class ChildBase(SQLModel):
    name: str = ""
    birth_year: int
    birth_month: int
    color: str | None = None


class Child(ChildBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int
    has_image: bool
    # set when the user deletes the child: the child is then hidden from the user,
    # but the child and its answers are retained for research
    deleted_at: datetime.datetime | None = Field(
        default=None, sa_type=DateTime(timezone=True)
    )


class ChildCreate(ChildBase):
    pass


class ChildUpdate(SQLModel):
    name: str = ""
    color: str | None = None
    id: int
    has_image: bool


class ChildPublic(ChildBase):
    id: int
    has_image: bool


class ChildSummaryPublic(ChildPublic):
    active_answer_session: bool
    session_progress: float
    session_remaining_seconds: float
    session_duration_seconds: int


InvitationKind = Literal["shared", "independent"]
InvitationStatus = Literal["pending", "accepted", "declined", "cancelled"]


class ChildObserver(SQLModel, table=True):
    """Shared access to a child, besides its owner's: only about current access."""

    __tablename__ = "child_observers"  # type: ignore[assignment]

    child_id: int = Field(primary_key=True, foreign_key="child.id", ondelete="CASCADE")
    user_id: int = Field(primary_key=True, index=True)


class ChildObserverInvitation(SQLModel, table=True):
    __tablename__ = "child_observer_invitations"  # type: ignore[assignment]
    __table_args__ = (
        Index(
            "uq_child_observer_invitations_pending",
            "child_id",
            "recipient_email",
            unique=True,
            postgresql_where=text("status = 'pending'"),
            sqlite_where=text("status = 'pending'"),
        ),
        {"sqlite_autoincrement": True},
    )

    id: int | None = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="child.id", ondelete="CASCADE", index=True)
    sender_user_id: int
    # Invitations are addressed to an email address rather than an account, so
    # that inviting an address does not reveal whether it has an account. The
    # invitation reaches whichever verified account has this address.
    recipient_email: str = Field(index=True)
    kind: InvitationKind = Field(sa_type=String)
    status: InvitationStatus = Field(default="pending", sa_type=String)
    created_at: datetime.datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )
    resolved_at: datetime.datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True))
    )


class IndependentChildLink(SQLModel, table=True):
    __tablename__ = "independent_child_links"  # type: ignore[assignment]
    __table_args__ = (
        CheckConstraint(
            "child_id_a < child_id_b", name="ck_independent_child_links_order"
        ),
    )

    child_id_a: int = Field(
        primary_key=True, foreign_key="child.id", ondelete="CASCADE"
    )
    child_id_b: int = Field(
        primary_key=True, foreign_key="child.id", ondelete="CASCADE", index=True
    )
