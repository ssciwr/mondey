from fastapi.testclient import TestClient
from sqlmodel import Session

from mondey_backend.models.questions import UserAnswer
from mondey_backend.models.questions import UserQuestion
from mondey_backend.models.users import UserRead


def test_user_data_completion_requires_login(public_client: TestClient):
    assert public_client.get("/users/user-data-complete/").status_code == 401


def test_new_required_question_blocks_child_and_milestone_activity(
    user_client: TestClient, session: Session, active_user: UserRead
):
    status_url = "/users/user-data-complete/"
    child_url = "/users/children/"
    child = {"name": "new child", "birth_year": 2021, "birth_month": 3}
    assert user_client.get(status_url).json() is True

    question = UserQuestion(id=4, component="textarea", visibility=True, required=True)
    session.add(question)
    session.commit()

    assert user_client.get(status_url).json() is False
    response = user_client.post(child_url, json=child)
    assert response.status_code == 403
    assert response.json()["detail"] == "USER_DATA_INCOMPLETE"
    assert user_client.get("/users/milestone-answers/1").status_code == 403
    assert user_client.get("/milestone-groups/1").status_code == 403
    assert len(user_client.get(child_url).json()) == 2

    session.add(
        UserAnswer(
            user_id=99, question_id=4, answer="Someone else", additional_answer=None
        )
    )
    session.commit()
    answer = {"question_id": 4, "answer": "  ", "additional_answer": None}
    assert user_client.put("/users/user-answers/", json=[answer]).status_code == 200
    assert user_client.get(status_url).json() is False
    assert session.get(UserAnswer, (active_user.id, 4)) is not None

    answer["answer"] = "Answer to the new question"
    assert user_client.put("/users/user-answers/", json=[answer]).status_code == 200
    assert user_client.get(status_url).json() is True
    assert user_client.post(child_url, json=child).status_code == 200
    assert user_client.get("/users/milestone-answers/1").status_code == 200


def test_user_data_completion_follows_question_visibility_and_additional_answers(
    user_client: TestClient, session: Session, active_user: UserRead
):
    hidden = session.get(UserQuestion, 3)
    assert hidden is not None
    hidden.required = True
    dependent = UserQuestion(
        id=4,
        visibility=True,
        depends_on_question_id=1,
        show_if_answer="other;yes",
    )
    required = UserQuestion(
        id=5,
        visibility=True,
        required=True,
        depends_on_question_id=4,
        show_if_answer="yes",
        additional_option="other",
    )
    session.add_all(
        [
            dependent,
            required,
            UserAnswer(
                user_id=active_user.id,
                question_id=4,
                answer="yes",
                additional_answer=None,
            ),
        ]
    )
    session.commit()

    status_url = "/users/user-data-complete/"
    assert user_client.get(status_url).json() is True

    parent = session.get(UserAnswer, (active_user.id, 1))
    assert parent is not None
    parent.answer = "yes"
    session.commit()
    assert user_client.get(status_url).json() is False

    answer = UserAnswer(
        user_id=active_user.id, question_id=5, answer="other", additional_answer=None
    )
    session.add(answer)
    session.commit()
    assert user_client.get(status_url).json() is False

    answer.additional_answer = "Details"
    session.commit()
    assert user_client.get(status_url).json() is True
