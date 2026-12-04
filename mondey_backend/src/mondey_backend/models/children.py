from __future__ import annotations

import datetime

from sqlalchemy import DateTime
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
