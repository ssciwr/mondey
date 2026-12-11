import datetime

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session
from sqlmodel import col
from sqlmodel import select

from mondey_backend.models.milestones import AdminSettings
from mondey_backend.models.milestones import MilestoneAnswer
from mondey_backend.models.milestones import MilestoneAnswerSession
from mondey_backend.statistics import get_milestone_answers


def open_rounds(session: Session, child_id: int) -> list[MilestoneAnswerSession]:
    return list(
        session.exec(
            select(MilestoneAnswerSession).where(
                col(MilestoneAnswerSession.child_id) == child_id,
                ~col(MilestoneAnswerSession.completed),
                ~col(MilestoneAnswerSession.expired),
            )
        )
    )


def continuous_answers(session: Session, child_id: int) -> list[MilestoneAnswer]:
    return list(
        session.exec(
            select(MilestoneAnswer)
            .where(
                col(MilestoneAnswer.child_id) == child_id,
                col(MilestoneAnswer.answer_session_id).is_(None),
            )
            .order_by(col(MilestoneAnswer.id))
        )
    )


def put_answer(client: TestClient, child_id: int, milestone_id: int, answer: int):
    return client.put(
        f"/users/continuous-milestone-answers/{child_id}",
        json={"milestone_id": milestone_id, "answer": answer},
    )


def test_get_continuous_answers_are_the_latest_round_answers(
    user_client: TestClient, session: Session
):
    response = user_client.get("/users/continuous-milestone-answers/1")
    assert response.status_code == 200
    # 9 month old child 1 is asked about milestones 1 and 2, last answered in round 4
    assert response.json() == {
        "child_id": 1,
        "answers": {
            "1": {"milestone_id": 1, "answer": 2, "answered_at": None},
            "2": {"milestone_id": 2, "answer": 0, "answered_at": None},
        },
    }
    # continuous observation does not start a round
    assert open_rounds(session, 1) == []


def test_get_continuous_answers_unanswered(user_client: TestClient):
    response = user_client.get("/users/continuous-milestone-answers/2")
    assert response.status_code == 200
    # 20 month old child 2 is asked about milestones 3, 4 and 5, and has no answers
    assert {
        milestone_id: answer["answer"]
        for milestone_id, answer in response.json()["answers"].items()
    } == {"3": -1, "4": -1, "5": -1}


def test_get_continuous_milestone_groups(
    user_client: TestClient,
    session: Session,
    milestone_group1: dict,
    milestone_group2: dict,
):
    response = user_client.get("/continuous-milestone-groups/2")
    assert response.status_code == 200
    # the same milestones as a new round for child 2 would ask about
    milestone_group1["milestones"] = milestone_group1["milestones"][0:1]
    assert response.json() == [milestone_group2, milestone_group1]
    assert open_rounds(session, 2) == []


def test_add_continuous_answers_keeps_every_answer(
    user_client: TestClient, session: Session
):
    assert put_answer(user_client, 2, 4, 1).status_code == 200
    response = put_answer(user_client, 2, 4, 2)
    assert response.status_code == 200
    assert response.json()["milestone_id"] == 4
    assert response.json()["answer"] == 2
    answers = continuous_answers(session, 2)
    assert [(a.milestone_id, a.answer) for a in answers] == [(4, 1), (4, 2)]
    for answer in answers:
        assert answer.user_id == 3
        assert answer.milestone_group_id == 2
        assert answer.answered_at is not None
    # the latest answer is the current one
    response = user_client.get("/users/continuous-milestone-answers/2")
    assert response.json()["answers"]["4"]["answer"] == 2
    assert response.json()["answers"]["5"]["answer"] == -1
    assert open_rounds(session, 2) == []


def test_continuous_answer_replaces_an_earlier_round_answer(user_client: TestClient):
    assert put_answer(user_client, 1, 2, 1).status_code == 200
    response = user_client.get("/users/continuous-milestone-answers/1")
    assert response.json()["answers"]["2"]["answer"] == 1
    # milestone 1 keeps its round 4 answer
    assert response.json()["answers"]["1"]["answer"] == 2


def test_continuous_answer_prefills_a_new_round(
    user_client: TestClient, session: Session
):
    assert put_answer(user_client, 1, 1, 3).status_code == 200
    response = user_client.get("/users/milestone-answers/1")
    assert response.status_code == 200
    # a continuous 3 does not count as achieved, so the milestone is still asked
    # about, but with the continuous answer already filled in
    answer = response.json()["answers"]["1"]
    assert answer["answer"] == 3
    assert answer["answered_at"] is not None
    assert response.json()["answers"]["2"]["answer"] == 0


def test_round_answer_saved_after_a_continuous_answer_is_current(
    user_client: TestClient,
):
    assert put_answer(user_client, 1, 1, 3).status_code == 200
    round_id = user_client.get("/users/milestone-answers/1").json()["id"]
    response = user_client.put(
        f"/users/milestone-answers/{round_id}", json={"milestone_id": 1, "answer": 1}
    )
    assert response.status_code == 200
    response = user_client.get("/users/continuous-milestone-answers/1")
    assert response.json()["answers"]["1"]["answer"] == 1


def test_continuous_answers_are_not_round_answers(
    user_client: TestClient, session: Session
):
    before = get_milestone_answers(session)
    assert put_answer(user_client, 1, 1, 3).status_code == 200
    after = get_milestone_answers(session)
    assert list(after.index) == list(before.index)
    # nor are they added to an open round
    round_id = user_client.get("/users/milestone-answers/1").json()["id"]
    assert put_answer(user_client, 1, 2, 3).status_code == 200
    answer_session = session.get(MilestoneAnswerSession, round_id)
    assert answer_session is not None
    session.refresh(answer_session)
    assert answer_session.answers[2].answer == 0


def test_add_continuous_answer_invalid(user_client: TestClient):
    assert put_answer(user_client, 2, 99, 1).status_code == 404
    assert put_answer(user_client, 2, 4, -1).status_code == 422
    assert put_answer(user_client, 2, 4, 4).status_code == 422


@pytest.mark.parametrize("client_type", ["research_client", "admin_client"])
def test_add_continuous_answer_needs_an_observer(
    client_type: str, request: pytest.FixtureRequest, session: Session
):
    client = request.getfixturevalue(client_type)
    # the admin can view child 1, but only its owner and observers can observe it
    assert put_answer(client, 1, 1, 3).status_code == 404
    assert continuous_answers(session, 1) == []


def test_get_continuous_answers_other_users_child(research_client: TestClient):
    assert (
        research_client.get("/users/continuous-milestone-answers/1").status_code == 404
    )
    assert research_client.get("/continuous-milestone-groups/1").status_code == 404


def test_current_feedback(user_client: TestClient):
    response = user_client.get("/users/feedback/child=1/current")
    assert response.status_code == 200
    assert list(response.json().keys()) == ["1"]
    response = user_client.get("/users/feedback/child=1/current/summary")
    assert response.status_code == 200
    # not enough statistics for milestone group feedback
    assert response.json() == {"1": -2}
    response = user_client.get("/users/feedback/child=1/current/detailed")
    assert response.status_code == 200
    # at 9 months, the round 4 answer of 2 to milestone 1 (expected at 6 months) is
    # green, and milestone 2 (expected at 12 months) is not expected yet
    assert response.json() == {"1": {"1": 1, "2": 1}}
    # a later continuous answer changes the current feedback
    assert put_answer(user_client, 1, 1, 0).status_code == 200
    response = user_client.get("/users/feedback/child=1/current/detailed")
    assert response.json() == {"1": {"1": -1, "2": 1}}


def test_current_feedback_only_for_answered_milestones(user_client: TestClient):
    response = user_client.get("/users/feedback/child=2/current/detailed")
    assert response.json() == {}
    assert put_answer(user_client, 2, 4, 3).status_code == 200
    response = user_client.get("/users/feedback/child=2/current/detailed")
    assert response.json() == {"2": {"4": 1}}
    response = user_client.get("/users/feedback/child=2/current/summary")
    assert response.json() == {"1": -2, "2": -2}


CURRENT_FEEDBACK_PATHS = [
    "/users/feedback/child=1/current",
    "/users/feedback/child=1/current/summary",
    "/users/feedback/child=1/current/detailed",
]


@pytest.mark.parametrize("path", CURRENT_FEEDBACK_PATHS)
@pytest.mark.parametrize(
    ("client_type", "status_code"),
    [("public_client", 401), ("research_client", 404), ("admin_client", 200)],
)
def test_current_feedback_access(
    path: str, client_type: str, status_code: int, request: pytest.FixtureRequest
):
    client = request.getfixturevalue(client_type)
    assert client.get(path).status_code == status_code


def test_current_feedback_hidden(user_client: TestClient, session: Session):
    session.add(AdminSettings(id=1, hide_all_feedback=True))
    session.commit()
    assert user_client.get("/users/feedback/child=1/current/summary").json() == {}
    assert user_client.get("/users/feedback/child=1/current/detailed").json() == {}


def test_delete_child_dry_run_counts_continuous_answers(user_client: TestClient):
    def affected_answers() -> int:
        response = user_client.delete("/users/children/1?dry_run=true")
        assert response.status_code == 200
        return sum(response.json()["children"].values())

    before = affected_answers()
    assert put_answer(user_client, 1, 1, 3).status_code == 200
    assert affected_answers() == before + 1


def test_continuous_answer_time(user_client: TestClient, session: Session):
    before = datetime.datetime.now(datetime.UTC)
    assert put_answer(user_client, 2, 4, 1).status_code == 200
    (answer,) = continuous_answers(session, 2)
    answered_at = answer.answered_at
    assert answered_at is not None
    if answered_at.tzinfo is None:
        answered_at = answered_at.replace(tzinfo=datetime.UTC)
    assert before <= answered_at <= datetime.datetime.now(datetime.UTC)
