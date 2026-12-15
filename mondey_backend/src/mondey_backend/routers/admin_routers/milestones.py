from __future__ import annotations

from collections.abc import Sequence

from fastapi import APIRouter
from fastapi import Query
from fastapi import UploadFile
from sqlalchemy import update
from sqlmodel import col
from sqlmodel import select

from ...dependencies import SessionDep
from ...dependencies import UserAsyncSessionDep
from ...models.milestones import Language
from ...models.milestones import Milestone
from ...models.milestones import MilestoneAdmin
from ...models.milestones import MilestoneAgeCurveParams
from ...models.milestones import MilestoneAgeScoreCollection
from ...models.milestones import MilestoneAgeScoreCollectionPublic
from ...models.milestones import MilestoneAnswer
from ...models.milestones import MilestoneAnswerSession
from ...models.milestones import MilestoneAnswerSessionAnalysis
from ...models.milestones import MilestoneGroup
from ...models.milestones import MilestoneGroupAdmin
from ...models.milestones import MilestoneGroupText
from ...models.milestones import MilestoneImage
from ...models.milestones import MilestoneText
from ...models.milestones import StatisticsUpdateResult
from ...models.milestones import SuspiciousState
from ...models.utils import DeleteResponse
from ...models.utils import ItemOrder
from ...statistics import analyse_answer_session
from ...statistics import async_update_stats
from ..utils import add
from ..utils import count_milestone_answers_for_milestone
from ..utils import get
from ..utils import get_admin_settings
from ..utils import get_milestone_age_curve_params
from ..utils import milestone_age_score_collection_public
from ..utils import milestone_group_image_path
from ..utils import milestone_image_path
from ..utils import update_item_orders
from ..utils import update_milestone_group_text
from ..utils import update_milestone_text
from ..utils import write_image_file


def create_router() -> APIRouter:
    router = APIRouter()

    @router.get("/milestone-groups/", response_model=list[MilestoneGroupAdmin])
    def get_milestone_groups_admin(session: SessionDep):
        milestone_groups = session.exec(
            select(MilestoneGroup).order_by(col(MilestoneGroup.order))
        ).all()
        return milestone_groups

    @router.post("/milestone-groups/", response_model=MilestoneGroupAdmin)
    def create_milestone_group_admin(
        session: SessionDep, draft: MilestoneGroupAdmin | None = None
    ):
        db_milestone_group = MilestoneGroup()
        if draft:
            db_milestone_group.sqlmodel_update(
                draft.model_dump(exclude={"id", "text", "milestones"})
            )
        session.add(db_milestone_group)
        session.flush()
        for language in session.exec(select(Language)).all():
            text = MilestoneGroupText(
                group_id=db_milestone_group.id, lang_id=language.id
            )
            if draft and language.id in draft.text:
                text.sqlmodel_update(
                    draft.text[language.id].model_dump(exclude={"group_id", "lang_id"})
                )
            session.add(text)
        session.commit()
        session.refresh(db_milestone_group)
        return db_milestone_group

    @router.put("/milestone-groups", response_model=MilestoneGroupAdmin)
    def update_milestone_group_admin(
        session: SessionDep,
        milestone_group: MilestoneGroupAdmin,
    ):
        db_milestone_group = get(session, MilestoneGroup, milestone_group.id)
        db_milestone_group.sqlmodel_update(
            milestone_group.model_dump(exclude={"text", "milestones"})
        )
        update_milestone_group_text(session, milestone_group)
        add(session, db_milestone_group)
        return db_milestone_group

    @router.delete(
        "/milestone-groups/{milestone_group_id}", response_model=DeleteResponse
    )
    def delete_milestone_group_admin(
        session: SessionDep,
        milestone_group_id: int,
        dry_run: bool = Query(
            True,
            description="When true, shows what would be deleted without actually deleting",
        ),
    ):
        milestone_group = get(session, MilestoneGroup, milestone_group_id)
        affected_milestone_answers = 0
        groups_milestone_ids = [
            milestone.id
            for milestone in milestone_group.milestones
            if milestone.id is not None
        ]

        for milestone_id in groups_milestone_ids:
            affected_milestone_answers += count_milestone_answers_for_milestone(
                session, milestone_id
            )

        if not dry_run:
            session.delete(milestone_group)
            session.commit()

        return {
            "ok": True,
            "dry_run": dry_run,
            "children": {
                "affectedMilestones": len(milestone_group.milestones),
                "affectedAnswers": affected_milestone_answers,
            },
        }

    @router.post("/milestone-groups/order/")
    def order_milestone_groups_admin(session: SessionDep, item_orders: list[ItemOrder]):
        update_item_orders(session, MilestoneGroup, item_orders)
        return {"ok": True}

    @router.put("/milestone-group-images/{milestone_group_id}")
    async def upload_milestone_group_image(
        session: SessionDep, milestone_group_id: int, file: UploadFile
    ):
        get(session, MilestoneGroup, milestone_group_id)
        write_image_file(file, milestone_group_image_path(milestone_group_id))
        return {"ok": True}

    @router.post("/milestones/{milestone_group_id}", response_model=MilestoneAdmin)
    def create_milestone(
        session: SessionDep,
        milestone_group_id: int,
        draft: MilestoneAdmin | None = None,
    ):
        db_milestone = Milestone(group_id=milestone_group_id)
        if draft:
            db_milestone.sqlmodel_update(
                draft.model_dump(exclude={"id", "text", "group_id", "images"})
            )
        session.add(db_milestone)
        session.flush()
        for language in session.exec(select(Language)).all():
            text = MilestoneText(milestone_id=db_milestone.id, lang_id=language.id)
            if draft and language.id in draft.text:
                text.sqlmodel_update(
                    draft.text[language.id].model_dump(
                        exclude={"milestone_id", "lang_id"}
                    )
                )
            session.add(text)
        session.commit()
        session.refresh(db_milestone)
        return db_milestone

    @router.put("/milestones/", response_model=MilestoneAdmin)
    def update_milestone(
        session: SessionDep,
        milestone: MilestoneAdmin,
    ):
        db_milestone = get(session, Milestone, milestone.id)
        group_changed = milestone.group_id != db_milestone.group_id
        db_milestone.sqlmodel_update(milestone.model_dump(exclude={"text", "images"}))
        if group_changed:
            # place the milestone at the end of its new group's ordering
            db_milestone.order = 999
            # update milestone_group_id on existing answers to the new group
            session.execute(
                update(MilestoneAnswer)
                .where(col(MilestoneAnswer.milestone_id) == milestone.id)
                .values(milestone_group_id=milestone.group_id)
            )
        update_milestone_text(session, milestone)
        add(session, db_milestone)
        return db_milestone

    @router.delete("/milestones/{milestone_id}", response_model=DeleteResponse)
    def delete_milestone(
        session: SessionDep,
        milestone_id: int,
        dry_run: bool = Query(
            True,
            description="When true, shows what would be deleted without actually deleting",
        ),
    ):
        affected_answers = count_milestone_answers_for_milestone(session, milestone_id)
        if not dry_run:
            milestone = get(session, Milestone, milestone_id)
            session.delete(milestone)
            session.commit()
        return {
            "ok": True,
            "dry_run": dry_run,
            "children": {"affectedAnswers": affected_answers},
        }

    @router.post("/milestones/order/")
    def order_milestones_admin(session: SessionDep, item_orders: list[ItemOrder]):
        update_item_orders(session, Milestone, item_orders)
        return {"ok": True}

    @router.post("/milestone-images/{milestone_id}", response_model=MilestoneImage)
    async def upload_milestone_image(
        session: SessionDep, milestone_id: int, file: UploadFile
    ):
        milestone = get(session, Milestone, milestone_id)
        milestone_image = MilestoneImage(milestone_id=milestone.id)
        add(session, milestone_image)
        write_image_file(file, milestone_image_path(milestone_image.id))
        return milestone_image

    @router.delete("/milestone-images/{milestone_image_id}")
    async def delete_milestone_image(session: SessionDep, milestone_image_id: int):
        milestone_image = get(session, MilestoneImage, milestone_image_id)
        milestone_image_path(milestone_image_id).unlink(missing_ok=True)
        session.delete(milestone_image)
        session.commit()
        return {"ok": True}

    @router.get("/milestone-age-scores/{milestone_id}")
    def get_milestone_age_scores(
        session: SessionDep, milestone_id: int
    ) -> MilestoneAgeScoreCollectionPublic:
        collection = get(session, MilestoneAgeScoreCollection, milestone_id)
        return milestone_age_score_collection_public(
            collection, get_milestone_age_curve_params(session)
        )

    @router.post("/milestone-age-scores/")
    def recalculate_milestone_age_scores(
        session: SessionDep, params: MilestoneAgeCurveParams
    ) -> Sequence[MilestoneAgeScoreCollectionPublic]:
        settings = get_admin_settings(session)
        for field, value in params.model_dump().items():
            setattr(settings, field, value)
        session.add(settings)
        session.commit()

        return [
            milestone_age_score_collection_public(collection, params)
            for collection in session.exec(select(MilestoneAgeScoreCollection)).all()
        ]

    @router.post(
        "/update-stats/",
        response_model=StatisticsUpdateResult,
    )
    async def admin_update_stats(
        session: SessionDep, user_session: UserAsyncSessionDep
    ):
        return await async_update_stats(session, user_session)

    @router.get(
        "/milestone-answer-sessions/",
        response_model=Sequence[MilestoneAnswerSession],
    )
    def get_milestone_answer_sessions(
        session: SessionDep,
    ) -> Sequence[MilestoneAnswerSession]:
        milestone_answer_sessions = session.exec(select(MilestoneAnswerSession)).all()
        return milestone_answer_sessions

    @router.post("/milestone-answer-sessions/{answer_session_id}")
    def modify_milestone_answer_session(
        session: SessionDep, answer_session_id: int, suspicious: bool
    ):
        # We accept bool input rather than enum since the admin only ever marks it as suspicious or not.
        answer_session = get(session, MilestoneAnswerSession, answer_session_id)
        if suspicious:
            answer_session.suspicious_state = SuspiciousState.admin_suspicious
        else:
            answer_session.suspicious_state = SuspiciousState.admin_not_suspicious
        session.add(answer_session)
        session.commit()
        return {"ok": True}

    @router.get(
        "/milestone-answer-session-analysis/{answer_session_id}",
        response_model=MilestoneAnswerSessionAnalysis,
    )
    def get_milestone_answer_session_analysis(
        session: SessionDep, answer_session_id: int
    ) -> MilestoneAnswerSessionAnalysis:
        milestone_answer_session = get(
            session, MilestoneAnswerSession, answer_session_id
        )
        return analyse_answer_session(
            session,
            milestone_answer_session,
            include_child_answer_flags=True,
            include_display_metadata=True,
        )

    return router
