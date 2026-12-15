from __future__ import annotations

from fastapi import APIRouter
from fastapi import Query
from sqlmodel import col
from sqlmodel import select

from ...dependencies import SessionDep
from ...models.milestones import Language
from ...models.questions import ChildQuestion
from ...models.questions import ChildQuestionAdmin
from ...models.questions import ChildQuestionText
from ...models.questions import UserQuestion
from ...models.questions import UserQuestionAdmin
from ...models.questions import UserQuestionText
from ...models.utils import DeleteResponse
from ...models.utils import ItemOrder
from ..utils import add
from ..utils import get
from ..utils import update_child_question_text
from ..utils import update_item_orders
from ..utils import update_user_question_text


def create_router() -> APIRouter:
    router = APIRouter()

    # User question CRUD endpoints
    @router.get("/user-questions/", response_model=list[UserQuestionAdmin])
    def get_user_questions_admin(session: SessionDep):
        user_questions = session.exec(
            select(UserQuestion).order_by(col(UserQuestion.order))
        ).all()
        return user_questions

    @router.post("/user-questions/", response_model=UserQuestionAdmin)
    def create_user_question(
        session: SessionDep, draft: UserQuestionAdmin | None = None
    ):
        user_question = UserQuestion()
        if draft:
            user_question.sqlmodel_update(draft.model_dump(exclude={"id", "text"}))
        session.add(user_question)
        session.flush()
        for language in session.exec(select(Language)).all():
            text = UserQuestionText(
                user_question_id=user_question.id, lang_id=language.id
            )
            if draft and language.id in draft.text:
                text.sqlmodel_update(
                    draft.text[language.id].model_dump(
                        exclude={"user_question_id", "lang_id"}
                    )
                )
            session.add(text)
        session.commit()
        session.refresh(user_question)
        return user_question

    @router.put("/user-questions/", response_model=UserQuestionAdmin)
    def update_user_question(
        session: SessionDep,
        user_question: UserQuestionAdmin,
    ):
        db_user_question = get(session, UserQuestion, user_question.id)
        db_user_question.sqlmodel_update(user_question.model_dump(exclude={"text"}))
        update_user_question_text(session, user_question)
        add(session, db_user_question)
        return db_user_question

    @router.delete("/user-questions/{user_question_id}", response_model=DeleteResponse)
    def delete_user_question(
        session: SessionDep,
        user_question_id: int,
        dry_run: bool = Query(
            True,
            description="When true, shows what would be deleted without actually deleting",
        ),
    ):
        question = get(session, UserQuestion, user_question_id)
        affected_answers = len(question.answers)
        if not dry_run:
            dependent_questions = session.exec(
                select(UserQuestion).where(
                    UserQuestion.depends_on_question_id == user_question_id
                )
            ).all()
            for dependent_question in dependent_questions:
                dependent_question.depends_on_question_id = None
                dependent_question.show_if_answer = ""
                session.add(dependent_question)
            session.delete(question)
            session.commit()

        return {
            "ok": True,
            "dry_run": dry_run,
            "children": {"affectedQuestionAnswers": affected_answers},
        }

    @router.post("/user-questions/order/")
    def order_user_questions_admin(session: SessionDep, item_orders: list[ItemOrder]):
        update_item_orders(session, UserQuestion, item_orders)
        return {"ok": True}

    # Child question CRUD endpoints, we include visible or invisible ones in this one...
    @router.get("/child-questions/", response_model=list[ChildQuestionAdmin])
    def get_child_questions_admin(session: SessionDep):
        user_questions = session.exec(
            select(ChildQuestion).order_by(col(ChildQuestion.order))
        ).all()
        return user_questions

    @router.post("/child-questions/", response_model=ChildQuestionAdmin)
    def create_child_question(
        session: SessionDep, draft: ChildQuestionAdmin | None = None
    ):
        child_question = ChildQuestion()
        if draft:
            child_question.sqlmodel_update(draft.model_dump(exclude={"id", "text"}))
        session.add(child_question)
        session.flush()
        for language in session.exec(select(Language)).all():
            text = ChildQuestionText(
                child_question_id=child_question.id, lang_id=language.id
            )
            if draft and language.id in draft.text:
                text.sqlmodel_update(
                    draft.text[language.id].model_dump(
                        exclude={"child_question_id", "lang_id"}
                    )
                )
            session.add(text)
        session.commit()
        session.refresh(child_question)
        return child_question

    @router.put("/child-questions/", response_model=ChildQuestionAdmin)
    def update_child_question(
        session: SessionDep,
        child_question: ChildQuestionAdmin,
    ):
        db_child_question = get(session, ChildQuestion, child_question.id)
        db_child_question.sqlmodel_update(child_question.model_dump(exclude={"text"}))
        update_child_question_text(session, child_question)
        add(session, db_child_question)
        return db_child_question

    @router.delete(
        "/child-questions/{child_question_id}", response_model=DeleteResponse
    )
    def delete_child_question(
        session: SessionDep,
        child_question_id: int,
        dry_run: bool = Query(
            True,
            description="When true, shows what would be deleted without actually deleting",
        ),
    ):
        question = get(session, ChildQuestion, child_question_id)
        affected_answers = len(question.answers)
        if not dry_run:
            dependent_questions = session.exec(
                select(ChildQuestion).where(
                    ChildQuestion.depends_on_question_id == child_question_id
                )
            ).all()
            for dependent_question in dependent_questions:
                dependent_question.depends_on_question_id = None
                dependent_question.show_if_answer = ""
                session.add(dependent_question)
            session.delete(question)
            session.commit()
        return {
            "ok": True,
            "dry_run": dry_run,
            "children": {"affectedQuestionAnswers": affected_answers},
        }

    @router.post("/child-questions/order/")
    def order_child_questions_admin(session: SessionDep, item_orders: list[ItemOrder]):
        update_item_orders(session, ChildQuestion, item_orders)
        return {"ok": True}

    return router
