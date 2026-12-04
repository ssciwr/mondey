from __future__ import annotations

from sqlmodel import Session
from sqlmodel import col
from sqlmodel import select

from .models.questions import UserAnswer
from .models.questions import UserQuestion


def user_data_is_complete(session: Session, user_id: int) -> bool:
    questions_and_answers = session.exec(
        select(UserQuestion, UserAnswer)
        .outerjoin(
            UserAnswer,
            (col(UserAnswer.question_id) == col(UserQuestion.id))
            & (col(UserAnswer.user_id) == user_id),
        )
        .where(col(UserQuestion.visibility))
    ).all()
    required_questions = [
        question for question, _ in questions_and_answers if question.required
    ]
    if not required_questions:
        return True

    answers = {
        question.id: answer
        for question, answer in questions_and_answers
        if answer is not None
    }
    dependencies = {
        question.id: (question.depends_on_question_id, triggers)
        for question, _ in questions_and_answers
        if question.depends_on_question_id is not None
        and (triggers := set(question.show_if_answer.split(";")) - {""})
    }

    # As in the form, a hidden question's answer cannot activate another question.
    while True:
        hidden = {
            question_id
            for question_id, (parent_id, triggers) in dependencies.items()
            if (parent := answers.get(parent_id)) is None
            or parent.answer not in triggers
        }
        if not hidden.intersection(answers):
            break
        for question_id in hidden:
            answers.pop(question_id, None)

    for question in required_questions:
        if question.id in hidden:
            continue
        answer = answers.get(question.id)
        if answer is None or not answer.answer.strip():
            return False
        if (
            answer.answer == question.additional_option
            and not (answer.additional_answer or "").strip()
        ):
            return False
    return True
