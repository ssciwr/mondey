from __future__ import annotations

from datetime import UTC
from datetime import datetime
from typing import Annotated

import numpy as np
from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import delete as sqlalchemy_delete
from sqlalchemy import func
from sqlmodel import col
from sqlmodel import select
from starlette.concurrency import run_in_threadpool

from ..dependencies import CurrentActiveUserDep
from ..dependencies import SessionDep
from ..dependencies import UserAsyncSessionDep
from ..dependencies import complete_user_data_router
from ..logging import logger
from ..models.children import Child
from ..models.children import ChildCreate
from ..models.children import ChildPublic
from ..models.children import ChildSummaryPublic
from ..models.children import ChildUpdate
from ..models.milestones import ContinuousMilestoneAnswersPublic
from ..models.milestones import CurrentMilestoneAnswerSessionPublic
from ..models.milestones import Milestone
from ..models.milestones import MilestoneAnswer
from ..models.milestones import MilestoneAnswerPublic
from ..models.milestones import MilestoneAnswerResponse
from ..models.milestones import MilestoneAnswerSession
from ..models.milestones import MilestoneAnswerSessionPublic
from ..models.milestones import MilestoneAnswerUpdate
from ..models.milestones import MilestoneGroupPublic
from ..models.questions import ChildAnswer
from ..models.questions import ChildAnswerPublic
from ..models.questions import UserAnswer
from ..models.questions import UserAnswerPublic
from ..models.users import AccessToken
from ..models.users import AccountDeletion
from ..models.users import User
from ..models.users import UserRead
from ..models.users import UserUpdate
from ..models.utils import DeleteResponse
from ..settings import app_settings
from ..user_data import user_data_is_complete
from ..users import UserManager
from ..users import deleted_user_email
from ..users import fastapi_users
from ..users import get_user_manager
from . import child_sharing
from .scores import compute_milestonegroup_feedback_detailed
from .scores import compute_milestonegroup_feedback_summary
from .utils import add
from .utils import child_access_condition
from .utils import child_image_path
from .utils import count_users_mondey_data
from .utils import current_milestone_answer_session
from .utils import current_milestone_answers
from .utils import expire_due_milestone_answer_sessions
from .utils import expire_milestone_answer_session_if_due
from .utils import get
from .utils import get_admin_settings
from .utils import get_db_child
from .utils import get_db_milestone_answer_session
from .utils import get_milestonegroups_for_answersession
from .utils import get_or_create_current_milestone_answer_session
from .utils import milestone_answer_session_deadline
from .utils import remove_child_for_user
from .utils import remove_users_children
from .utils import session_remaining_seconds
from .utils import write_image_file


def summary_feedback(
    session: SessionDep, answer_session: MilestoneAnswerSession
) -> dict[int, int]:
    admin_settings = get_admin_settings(session)
    # Return empty feedback if milestone group feedback or all feedback is disabled
    if admin_settings.hide_milestone_group_feedback or admin_settings.hide_all_feedback:
        return {}
    return compute_milestonegroup_feedback_summary(session, answer_session)


def detailed_feedback(
    session: SessionDep, answer_session: MilestoneAnswerSession
) -> dict[int, dict[int, int]]:
    admin_settings = get_admin_settings(session)
    # Return empty feedback if milestone feedback or all feedback is disabled
    if admin_settings.hide_milestone_feedback or admin_settings.hide_all_feedback:
        return {}
    return compute_milestonegroup_feedback_detailed(session, answer_session)


def create_router() -> APIRouter:
    router = APIRouter(prefix="/users", tags=["users"])
    # endpoints that need the user's required profile answers first
    gated = complete_user_data_router()
    router.include_router(
        fastapi_users.get_users_router(UserRead, UserUpdate, requires_verification=True)
    )
    router.include_router(child_sharing.create_router())

    # account endpoints
    # NB: a sub-path of /users/me, so that it cannot be shadowed by the
    # superuser-only `DELETE /users/{id}` route of the fastapi-users router above.
    @router.delete("/me/account", response_model=DeleteResponse)
    async def delete_current_user_account(
        session: SessionDep,
        user_session: UserAsyncSessionDep,
        current_active_user: CurrentActiveUserDep,
        user_manager: Annotated[UserManager, Depends(get_user_manager)],
        body: AccountDeletion,
        dry_run: bool = Query(
            True,
            description="When true, shows what would be deleted without actually deleting",
        ),
    ):
        """Delete the current user's account.

        The account is deactivated and anonymized, and the user's children are deleted
        (see `delete_child`), but the user's and their children's answers are retained
        for research, as agreed to on registration.
        """
        affected = count_users_mondey_data(session, current_active_user.id)
        if dry_run:
            return {"ok": True, "dry_run": dry_run, "children": affected}

        user = await user_session.get(
            User, current_active_user.id, with_for_update=True, populate_existing=True
        )
        if user is None:
            raise HTTPException(401)
        verified, _ = user_manager.password_helper.verify_and_update(
            body.password.get_secret_value(), user.hashed_password
        )
        if not verified:
            logger.warning(
                f"Failed password check when deleting account of user {user.id}"
            )
            raise HTTPException(400, "LOGIN_BAD_CREDENTIALS")

        # uses the account's email address, so must run before it is replaced
        await run_in_threadpool(
            remove_users_children, session, user.id, user.email, body.inheritors
        )
        await user_session.execute(
            sqlalchemy_delete(AccessToken).where(AccessToken.user_id == user.id)
        )
        await user_session.commit()
        password_helper = user_manager.password_helper
        await user_manager.user_db.update(
            user,
            {
                "email": deleted_user_email(user),
                "hashed_password": password_helper.hash(password_helper.generate()),
                "is_active": False,
                "deleted_at": datetime.now(UTC),
            },
        )
        logger.info(f"Deleted account of user {user.id}, retaining their data")

        return {"ok": True, "dry_run": dry_run, "children": affected}

    # children endpoints
    @router.get("/children/", response_model=list[ChildSummaryPublic])
    def get_children(session: SessionDep, current_active_user: CurrentActiveUserDep):
        child_summaries: list[ChildSummaryPublic] = []
        session_duration_seconds = int(
            app_settings.milestone_answer_session_duration.total_seconds()
        )
        children = session.exec(
            select(Child)
            .where(child_access_condition(current_active_user.id))
            .order_by(col(Child.id))
        ).all()
        for child in children:
            assert child.id is not None
            milestone_answer_session = current_milestone_answer_session(
                session, child.id
            )
            child_summary = ChildSummaryPublic.model_validate(
                child,
                update={
                    "active_answer_session": False,
                    "session_progress": 0,
                    "session_remaining_seconds": 0,
                    "session_duration_seconds": session_duration_seconds,
                },
            )
            if milestone_answer_session is not None:
                child_summary.active_answer_session = True
                answers = np.array(
                    list(a.answer for a in milestone_answer_session.answers.values())
                )
                child_summary.session_progress = np.nan_to_num(
                    np.mean(answers >= 0, dtype=np.float64)
                )
                child_summary.session_remaining_seconds = session_remaining_seconds(
                    milestone_answer_session
                )
            child_summaries.append(child_summary)
        session.commit()
        return child_summaries

    @router.get("/children/{child_id}", response_model=ChildPublic)
    def get_child(
        session: SessionDep, current_active_user: CurrentActiveUserDep, child_id: int
    ):
        child = get_db_child(session, current_active_user, child_id)
        return child

    @gated.post("/children/", response_model=ChildPublic)
    def create_child(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child: ChildCreate,
    ):
        if datetime(child.birth_year, child.birth_month, 1) > datetime.now():
            raise HTTPException(400, "Birth date must be in the past")

        db_child = Child.model_validate(
            child, update={"user_id": current_active_user.id, "has_image": False}
        )
        add(session, db_child)
        return db_child

    @gated.put("/children/", response_model=ChildPublic)
    def update_child(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child: ChildUpdate,
    ):
        db_child = get_db_child(session, current_active_user, child.id, for_update=True)
        db_child.sqlmodel_update(child.model_dump(exclude={"id", "has_image"}))
        session.commit()
        return db_child

    @router.delete(
        "/children/{child_id}",
        response_model=DeleteResponse,
        response_model_exclude_none=True,
    )
    def delete_child(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
        dry_run: bool = Query(
            True,
            description="When true, shows what would be deleted without actually deleting",
        ),
        inheritor_id: int | None = Query(
            None,
            description="The observer who inherits a shared child from its owner",
        ),
    ):
        """Delete the child for the current user.

        A shared child is only deleted once nobody has access to it any more: an
        observer just loses their access, and its owner must name an observer to
        inherit it.
        """
        child = get_db_child(session, current_active_user, child_id, for_update=True)
        if not dry_run:
            remove_child_for_user(session, current_active_user, child, inheritor_id)
            return {"ok": True, "dry_run": dry_run, "children": {}}
        affected_child_answers = session.exec(
            select(func.count())
            .select_from(MilestoneAnswer)
            .where(col(MilestoneAnswer.child_id) == child_id)
        ).one()
        return {
            "ok": True,
            "dry_run": dry_run,
            "children": {"affectedAnswers": affected_child_answers},
        }

    @router.get("/children-images/{child_id}", response_class=FileResponse)
    async def get_child_image(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
    ):
        child = get_db_child(session, current_active_user, child_id)
        image_path = child_image_path(child_id)
        if child.has_image and image_path.exists():
            return FileResponse(image_path, media_type="image/webp")
        raise HTTPException(404)

    @gated.put("/children-images/{child_id}")
    def upload_child_image(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
        file: UploadFile,
    ):
        child = get_db_child(session, current_active_user, child_id, for_update=True)
        write_image_file(file, child_image_path(child_id))
        child.has_image = True
        session.commit()
        return {"ok": True}

    @router.delete("/children-images/{child_id}")
    def delete_child_image(
        session: SessionDep, current_active_user: CurrentActiveUserDep, child_id: int
    ):
        child = get_db_child(session, current_active_user, child_id, for_update=True)
        child.has_image = False
        child_image_path(child.id).unlink(missing_ok=True)
        session.commit()
        return {"ok": True}

    # milestone endpoints
    @gated.get(
        "/milestone-answers/{child_id}",
        response_model=CurrentMilestoneAnswerSessionPublic,
    )
    def get_current_milestone_answer_session(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
    ):
        answer_session = get_or_create_current_milestone_answer_session(
            session, current_active_user, child_id
        )
        return CurrentMilestoneAnswerSessionPublic.model_validate(
            answer_session,
            update={"deadline": milestone_answer_session_deadline(answer_session)},
        )

    @gated.put(
        "/milestone-answers/{milestone_answer_session_id}",
        response_model=MilestoneAnswerResponse,
    )
    def update_milestone_answer(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        milestone_answer_session_id: int,
        answer: MilestoneAnswerUpdate,
    ):
        answer_session = get_db_milestone_answer_session(
            session,
            current_active_user,
            milestone_answer_session_id,
            for_update=True,
        )
        now = datetime.now(UTC)
        if expire_milestone_answer_session_if_due(answer_session, now):
            session.commit()
        if answer_session.expired or answer_session.completed:
            raise HTTPException(401, "Answer session has expired")
        milestone_answer = answer_session.answers.get(answer.milestone_id)
        if milestone_answer is None:
            raise HTTPException(401)
        milestone_answer.answer = answer.answer
        milestone_answer.answered_at = now
        milestone_answer.user_id = current_active_user.id
        session.commit()
        return MilestoneAnswerResponse(
            answer=MilestoneAnswerPublic.model_validate(milestone_answer),
            session_completed=False,
        )

    @gated.post(
        "/milestone-answers/{milestone_answer_session_id}/complete",
        response_model=MilestoneAnswerSessionPublic,
    )
    def complete_milestone_answer_session(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        milestone_answer_session_id: int,
    ):
        answer_session = get_db_milestone_answer_session(
            session,
            current_active_user,
            milestone_answer_session_id,
            for_update=True,
        )
        now = datetime.now(UTC)
        if expire_milestone_answer_session_if_due(answer_session, now):
            session.commit()
        if answer_session.completed:
            return answer_session
        if answer_session.expired:
            raise HTTPException(409, "Answer session has expired")
        if not answer_session.can_complete:
            raise HTTPException(
                409, "Answer all milestones before completing the session"
            )
        answer_session.mark_completed(now)
        session.commit()
        return answer_session

    # continuous observation: answers that are not part of an observation round
    @gated.get(
        "/continuous-milestone-answers/{child_id}",
        response_model=ContinuousMilestoneAnswersPublic,
    )
    def get_continuous_milestone_answers(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
    ):
        child = get_db_child(session, current_active_user, child_id)
        return current_milestone_answers(session, child)

    @gated.put(
        "/continuous-milestone-answers/{child_id}",
        response_model=MilestoneAnswerPublic,
    )
    def add_continuous_milestone_answer(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
        answer: MilestoneAnswerUpdate,
    ):
        get_db_child(session, current_active_user, child_id, access="observe")
        milestone = get(session, Milestone, answer.milestone_id)
        if milestone.group_id is None:
            raise HTTPException(404, "Milestone has no group")
        # every answer is kept, the latest one is the current answer
        milestone_answer = MilestoneAnswer(
            child_id=child_id,
            milestone_id=milestone.id,
            milestone_group_id=milestone.group_id,
            answer=answer.answer,
            answered_at=datetime.now(UTC),
            user_id=current_active_user.id,
        )
        session.add(milestone_answer)
        session.commit()
        return milestone_answer

    # Endpoints for answers to user question
    @router.get("/user-data-complete/")
    def get_user_data_complete(
        session: SessionDep, current_active_user: CurrentActiveUserDep
    ) -> bool:
        return user_data_is_complete(session, current_active_user.id)

    @router.get("/user-answers/", response_model=list[UserAnswerPublic])
    def get_current_user_answers(
        session: SessionDep, current_active_user: CurrentActiveUserDep
    ):
        answers = session.exec(
            select(UserAnswer).where(col(UserAnswer.user_id) == current_active_user.id)
        ).all()

        return answers

    @router.put("/user-answers/", response_model=list[UserAnswerPublic])
    def update_current_user_answers(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        new_answers: list[UserAnswerPublic],
    ):
        for new_answer in new_answers:
            current_answer = session.get(
                UserAnswer, (current_active_user.id, new_answer.question_id)
            )

            if current_answer is None:
                current_answer = UserAnswer.model_validate(
                    new_answer, update={"user_id": current_active_user.id}
                )
                session.add(current_answer)
            else:
                current_answer.sqlmodel_update(new_answer.model_dump())

        session.commit()
        return new_answers

    # Endpoints for answers to child question
    @router.get(
        "/children-answers/{child_id}", response_model=dict[int, ChildAnswerPublic]
    )
    def get_current_child_answers(
        session: SessionDep, child_id: int, current_active_user: CurrentActiveUserDep
    ):
        get_db_child(session, current_active_user, child_id)
        answers = session.exec(
            select(ChildAnswer).where(col(ChildAnswer.child_id) == child_id)
        ).all()

        return {answer.question_id: answer for answer in answers}

    @gated.put("/children-answers/{child_id}")
    def update_current_child_answers(
        session: SessionDep,
        child_id: int,
        current_active_user: CurrentActiveUserDep,
        new_answers: dict[int, ChildAnswerPublic],
    ):
        get_db_child(session, current_active_user, child_id, for_update=True)

        for new_answer in new_answers.values():
            current_answer = session.get(
                ChildAnswer, (child_id, new_answer.question_id)
            )

            if current_answer is None:
                current_answer = ChildAnswer.model_validate(
                    new_answer,
                    update={
                        "child_id": child_id,
                    },
                )
                session.add(current_answer)
            else:
                current_answer.sqlmodel_update(new_answer.model_dump())
        session.commit()

        return {"ok": True}

    @router.get(
        "/milestone-answers-sessions/{child_id}",
        response_model=dict[int, MilestoneAnswerSessionPublic],
    )
    def get_completed_milestone_answer_sessions(
        session: SessionDep, current_active_user: CurrentActiveUserDep, child_id: int
    ) -> dict[int, MilestoneAnswerSessionPublic]:
        get_db_child(session, current_active_user, child_id)
        expire_due_milestone_answer_sessions(session, child_id)
        milestone_answer_sessions = {
            mas.id: mas  # type: ignore
            for mas in session.exec(
                select(MilestoneAnswerSession).where(
                    (col(MilestoneAnswerSession.child_id) == child_id)
                    & col(MilestoneAnswerSession.completed)
                )
            ).all()
        }
        session.commit()
        return milestone_answer_sessions  # type: ignore

    @router.get(
        "/feedback/answersession={answersession_id}",
        response_model=dict[int, MilestoneGroupPublic],
    )
    def get_milestonegroups_for_session(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        answersession_id: int,
    ):
        answersession = get_db_milestone_answer_session(
            session, current_active_user, answersession_id
        )
        return get_milestonegroups_for_answersession(session, answersession)

    @router.get(
        "/feedback/answersession={answersession_id}/summary",
        response_model=dict[int, int],
    )
    def get_summary_feedback_for_answersession(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        answersession_id: int,
    ) -> dict[int, int]:
        answersession = get_db_milestone_answer_session(
            session, current_active_user, answersession_id
        )
        return summary_feedback(session, answersession)

    @router.get(
        "/feedback/answersession={answersession_id}/detailed",
        response_model=dict[int, dict[int, int]],
    )
    def get_detailed_feedback_for_answersession(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        answersession_id: int,
    ) -> dict[int, dict[int, int]]:
        answersession = get_db_milestone_answer_session(
            session, current_active_user, answersession_id
        )
        return detailed_feedback(session, answersession)

    # the current feedback, from the latest answers to the milestones a new round
    # would ask about today
    @router.get(
        "/feedback/child={child_id}/current",
        response_model=dict[int, MilestoneGroupPublic],
    )
    def get_milestonegroups_for_current_answers(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
    ):
        child = get_db_child(session, current_active_user, child_id)
        return get_milestonegroups_for_answersession(
            session, current_milestone_answers(session, child)
        )

    @router.get(
        "/feedback/child={child_id}/current/summary",
        response_model=dict[int, int],
    )
    def get_summary_feedback_for_current_answers(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
    ) -> dict[int, int]:
        child = get_db_child(session, current_active_user, child_id)
        return summary_feedback(session, current_milestone_answers(session, child))

    @router.get(
        "/feedback/child={child_id}/current/detailed",
        response_model=dict[int, dict[int, int]],
    )
    def get_detailed_feedback_for_current_answers(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
    ) -> dict[int, dict[int, int]]:
        child = get_db_child(session, current_active_user, child_id)
        return detailed_feedback(session, current_milestone_answers(session, child))

    router.include_router(gated)
    return router
