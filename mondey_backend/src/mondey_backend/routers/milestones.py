from __future__ import annotations

from collections.abc import Iterable
from collections.abc import Sequence

from fastapi import APIRouter
from sqlalchemy.orm import lazyload
from sqlmodel import col
from sqlmodel import select

from ..dependencies import CurrentActiveUserDep
from ..dependencies import SessionDep
from ..dependencies import complete_user_data_router
from ..models.milestones import Language
from ..models.milestones import Milestone
from ..models.milestones import MilestoneGroup
from ..models.milestones import MilestoneGroupPublic
from ..models.milestones import MilestonePublic
from .utils import get
from .utils import get_db_child
from .utils import get_or_create_current_milestone_answer_session
from .utils import milestones_for_new_round


def milestone_groups_with(
    session: SessionDep, milestone_ids: Iterable[int | None]
) -> Sequence[MilestoneGroup]:
    """All milestone groups, each with only those of its milestones in milestone_ids."""
    return session.exec(
        select(MilestoneGroup)
        .order_by(col(MilestoneGroup.order))
        .options(
            lazyload(
                MilestoneGroup.milestones.and_(
                    col(Milestone.id).in_(list(milestone_ids))
                )
            )
        )
    ).all()


def create_router() -> APIRouter:
    router = APIRouter(tags=["milestones"])
    # endpoints that need the user's required profile answers first
    gated = complete_user_data_router()

    @router.get("/languages/", response_model=list[str])
    def get_languages(
        session: SessionDep,
    ):
        return [language.id for language in session.exec(select(Language)).all()]

    @router.get("/milestones/", response_model=list[MilestonePublic])
    def get_milestones(
        session: SessionDep,
    ):
        milestones = session.exec(
            select(Milestone).order_by(col(Milestone.order))
        ).all()
        return milestones

    @router.get("/milestones/{milestone_id}", response_model=MilestonePublic)
    def get_milestone(session: SessionDep, milestone_id: int):
        return get(session, Milestone, milestone_id)

    @gated.get(
        "/milestone-groups/{child_id}", response_model=list[MilestoneGroupPublic]
    )
    def get_milestone_groups(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
    ):
        milestone_answer_session = get_or_create_current_milestone_answer_session(
            session, current_active_user, child_id
        )
        return milestone_groups_with(session, milestone_answer_session.answers.keys())

    @gated.get(
        "/continuous-milestone-groups/{child_id}",
        response_model=list[MilestoneGroupPublic],
    )
    def get_continuous_milestone_groups(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
    ):
        child = get_db_child(session, current_active_user, child_id)
        return milestone_groups_with(
            session,
            [milestone.id for milestone in milestones_for_new_round(session, child)],
        )

    router.include_router(gated)
    return router
