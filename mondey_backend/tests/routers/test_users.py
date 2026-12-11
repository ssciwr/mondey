import datetime
import pathlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlmodel import Session
from sqlmodel import col

from mondey_backend.models.children import Child
from mondey_backend.models.milestones import Milestone
from mondey_backend.models.milestones import MilestoneAnswer
from mondey_backend.models.milestones import MilestoneAnswerSession
from mondey_backend.models.milestones import SuspiciousState
from mondey_backend.models.questions import ChildAnswer
from mondey_backend.routers.utils import child_image_path
from mondey_backend.settings import app_settings


def _is_approx_now(iso_date_string: str, delta=datetime.timedelta(hours=1)) -> bool:
    return (
        datetime.datetime.now(datetime.UTC)
        - datetime.datetime.fromisoformat(iso_date_string)
        < delta
    )


def test_get_child(
    user_client: TestClient, children: list[dict[str, str | bool | int]]
):
    response = user_client.get("/users/children/1")
    assert response.status_code == 200
    assert response.json() == children[0]


def test_get_child_fail(
    user_client: TestClient, children: list[dict[str, str | bool | int]]
):
    response = user_client.get("/users/children/605")
    assert response.status_code == 404


@pytest.mark.parametrize("duration_days", [14, 7])
def test_get_children_of_user(
    user_client: TestClient,
    children: list[dict[str, str | bool | int]],
    monkeypatch: pytest.MonkeyPatch,
    duration_days: int,
):
    monkeypatch.setattr(
        app_settings, "MILESTONE_ANSWER_SESSION_DURATION_DAYS", duration_days
    )
    duration_seconds = datetime.timedelta(days=duration_days).total_seconds()
    response = user_client.get("/users/children/")
    assert response.status_code == 200
    assert len(response.json()) == 2
    for child, response_child in zip(children, response.json(), strict=False):
        for key, value in child.items():
            assert response_child[key] == value
        # both children have no active session
        # (child 1 answered all the milestones in their only session so it is completed, child 2 has no sessions at all)
        assert response_child["active_answer_session"] is False
        assert response_child["session_duration_seconds"] == duration_seconds

    # create a new session for both children
    for child_id in [1, 2]:
        assert (
            user_client.get(f"/users/milestone-answers/{child_id}").status_code == 200
        )

    response = user_client.get("/users/children/")
    assert response.status_code == 200
    assert len(response.json()) == 2

    for child, response_child in zip(children, response.json(), strict=False):
        for key, value in child.items():
            assert response_child[key] == value
        assert response_child["active_answer_session"] is True
        assert response_child["session_progress"] == (1.0 if child["id"] == 1 else 0.0)
        assert response_child["session_duration_seconds"] == duration_seconds
        assert response_child["session_remaining_seconds"] == pytest.approx(
            duration_seconds, abs=5
        )


def test_get_children_no_children(research_client: TestClient):
    response = research_client.get("/users/children/")
    assert response.status_code == 200
    assert response.json() == []


def test_get_children_admin_user_1_child(
    admin_client: TestClient, children: list[dict[str, str | bool | int]]
):
    response = admin_client.get("/users/children/")
    assert response.status_code == 200
    assert len(response.json()) == 1
    for key, value in children[2].items():
        assert response.json()[0][key] == value
    assert "session_progress" in response.json()[0]
    assert "active_answer_session" in response.json()[0]
    assert "session_remaining_seconds" in response.json()[0]


def test_get_children_invalid_user(public_client: TestClient):
    response = public_client.get("/users/children/")
    assert response.status_code == 401


def test_get_child_image(user_client: TestClient):
    response = user_client.get("/users/children-images/2")
    assert response.status_code == 200


def test_get_child_image_no_image(user_client: TestClient):
    response = user_client.get("/users/children-images/11")
    assert response.status_code == 404


expected_created_child = {
    "id": 5,
    "name": "new child",
    "birth_year": 2021,
    "birth_month": 3,
    "has_image": False,
    "color": "#000000",
}


@pytest.mark.parametrize("birth_fields", [{}, {"birth_year": 2020, "birth_month": 9}])
def test_create_update_and_delete_child(
    user_client: TestClient, birth_fields: dict[str, int]
):
    assert len(user_client.get("/users/children/").json()) == 2
    response_create = user_client.post(
        "/users/children/",
        json={
            "name": "new child",
            "birth_year": 2021,
            "birth_month": 3,
            "color": "#000000",
        },
    )
    assert response_create.status_code == 200
    assert response_create.json() == expected_created_child
    assert len(user_client.get("/users/children/").json()) == 3
    response_update = user_client.put(
        "/users/children/",
        json={
            "id": 5,
            "name": "c",
            "has_image": False,
            "color": "af4413",
            **birth_fields,
        },
    )
    assert response_update.status_code == 200
    updated_child = {
        **expected_created_child,
        "name": "c",
        "color": "af4413",
    }
    assert response_update.json() == updated_child
    assert user_client.get("/users/children/5").json() == updated_child
    assert len(user_client.get("/users/children/").json()) == 3
    response_delete = user_client.delete("/users/children/5?dry_run=false")
    assert response_delete.status_code == 200
    assert len(user_client.get("/users/children/").json()) == 2
    assert user_client.get("/users/children/5").status_code == 404


def test_create_future_child_fails(user_client: TestClient):
    assert len(user_client.get("/users/children/").json()) == 2
    response_create = user_client.post(
        "/users/children/",
        json={
            "name": "new child with future birth date",
            "birth_year": 2099,
            "birth_month": 3,
            "color": "#000000",
        },
    )
    assert response_create.status_code == 400
    assert len(user_client.get("/users/children/").json()) == 2


def test_delete_dry_run_does_not_delete_child(user_client: TestClient):
    assert len(user_client.get("/users/children/").json()) == 2
    response_create = user_client.post(
        "/users/children/",
        json={
            "name": "new child",
            "birth_year": 2021,
            "birth_month": 3,
            "color": "#000000",
        },
    )
    assert response_create.status_code == 200
    assert response_create.json() == expected_created_child

    assert len(user_client.get("/users/children/").json()) == 3  # will be a dry run
    response_delete = user_client.delete("/users/children/5")
    assert response_delete.status_code == 200
    assert len(user_client.get("/users/children/").json()) == 3


def test_delete_child_retains_answers(
    session, user_client: TestClient, private_dir: pathlib.Path
):
    assert len(user_client.get("/users/children/").json()) == 2

    # Count initial MilestoneAnswerSessions
    initial_sessions_stmt = select(MilestoneAnswerSession)
    initial_sessions_count = len(session.exec(initial_sessions_stmt).all())

    response_create = user_client.post(
        "/users/children/",
        json={
            "name": "new child",
            "birth_year": 2021,
            "birth_month": 3,
            "color": "#000000",
        },
    )
    assert response_create.status_code == 200
    new_child_id = 5
    assert response_create.json() == {
        "id": new_child_id,
        "name": "new child",
        "birth_year": 2021,
        "birth_month": 3,
        "has_image": False,
        "color": "#000000",
    }

    child_sessions_stmt = select(MilestoneAnswerSession).where(
        col(MilestoneAnswerSession.child_id) == new_child_id
    )
    child_sessions = session.exec(child_sessions_stmt).all()
    assert len(child_sessions) == 0

    # Create a MilestoneAnswerSession for the new child
    milestone_answer_session = MilestoneAnswerSession(
        child_id=new_child_id,
        user_id=1,
        expired=False,
        completed=False,
        included_in_statistics=True,
        suspicious_state=SuspiciousState.not_suspicious,
    )
    session.add(milestone_answer_session)
    session.flush()

    # Add a MilestoneAnswer to the session
    milestone_answer = MilestoneAnswer(
        answer_session_id=milestone_answer_session.id,
        child_id=new_child_id,
        milestone_id=1,
        milestone_group_id=1,
        answer=2,
    )
    session.add(milestone_answer)
    session.flush()

    child_question_answer = ChildAnswer(
        child_id=new_child_id,
        question_id=1,
        answer="FakeAnswer",
        additional_answer=None,
    )

    session.add(child_question_answer)
    session.commit()

    # Verify milestone answer session was created
    child_sessions_stmt = select(MilestoneAnswerSession).where(
        col(MilestoneAnswerSession.child_id) == new_child_id
    )
    child_sessions = session.exec(child_sessions_stmt).all()
    assert len(child_sessions) == 1

    # Verify total milestone sessions increased by 1
    after_create_sessions_stmt = select(MilestoneAnswerSession)
    after_create_sessions_count = len(session.exec(after_create_sessions_stmt).all())
    assert after_create_sessions_count == initial_sessions_count + 1

    child_answer = select(ChildAnswer).where(col(ChildAnswer.child_id) == new_child_id)
    child_answers = session.exec(child_answer).all()
    assert len(child_answers) == 1

    # dry run case:
    response_delete = user_client.delete(f"/users/children/{new_child_id}")
    assert response_delete.status_code == 200
    assert len(user_client.get("/users/children/").json()) == 3

    deleted_child_sessions = session.exec(child_sessions_stmt).all()
    assert len(deleted_child_sessions) == 1

    image_path = child_image_path(new_child_id)
    image_path.write_bytes(b"not really an image")

    response_delete = user_client.delete(
        f"/users/children/{new_child_id}?dry_run=false"
    )
    assert response_delete.json()["ok"]
    assert len(user_client.get("/users/children/").json()) == 2
    assert user_client.get(f"/users/children/{new_child_id}").status_code == 404
    assert (
        user_client.get(f"/users/milestone-answers/{new_child_id}").status_code == 404
    )

    # the child is kept, but marked as deleted and without its name or image
    session.expire_all()
    child = session.get(Child, new_child_id)
    assert child is not None
    assert child.deleted_at is not None
    assert child.name == ""
    assert child.has_image is False
    assert not image_path.is_file()

    # and all of its answers are retained
    assert len(session.exec(child_sessions_stmt).all()) == 1
    assert len(session.exec(child_answer).all()) == 1
    assert (
        len(session.exec(select(MilestoneAnswerSession)).all())
        == after_create_sessions_count
    )


def test_admin_delete_users_child_retains_its_data(session, admin_client: TestClient):
    response_delete = admin_client.delete("/users/children/1?dry_run=false")
    assert response_delete.status_code == 200
    session.expire_all()
    child = session.get(Child, 1)
    assert child is not None
    assert child.deleted_at is not None


def test_test_account_delete_child_retains_its_data(
    session, test_account_client: TestClient
):
    test_account_child_id = 4
    child_sessions_stmt = select(MilestoneAnswerSession).where(
        col(MilestoneAnswerSession.child_id) == test_account_child_id
    )
    sessions_before = len(session.exec(child_sessions_stmt).all())
    assert sessions_before > 0

    response_delete = test_account_client.delete(
        f"/users/children/{test_account_child_id}?dry_run=false"
    )
    assert response_delete.status_code == 200
    assert test_account_client.get("/users/children/").json() == []

    session.expire_all()
    child = session.get(Child, test_account_child_id)
    assert child is not None
    assert child.deleted_at is not None
    assert len(session.exec(child_sessions_stmt).all()) == sessions_before


def test_upload_child_image(
    user_client: TestClient,
    private_dir: pathlib.Path,
    image_file_jpg_1600_1200: pathlib.Path,
):
    private_dir_image_file = private_dir / "children" / "1.webp"
    # child 1 does not have an image:
    assert not private_dir_image_file.is_file()
    assert user_client.get("/users/children/").json()[0]["has_image"] is False
    assert user_client.get("/users/children-images/1").status_code == 404

    # add an image for the first child
    with open(image_file_jpg_1600_1200, "rb") as f:
        response = user_client.put(
            "/users/children-images/1",
            files={"file": ("filename", f, "image/jpeg")},
        )
    assert response.status_code == 200
    assert private_dir_image_file.is_file()
    assert user_client.get("/users/children/").json()[0]["has_image"] is True
    assert user_client.get("/users/children-images/1").status_code == 200


def test_delete_child_image(
    user_client: TestClient,
    private_dir: pathlib.Path,
    image_file_png_1100_1100: pathlib.Path,
):
    children_dir = private_dir / "children"
    # add an image for the first child
    with open(image_file_png_1100_1100, "rb") as f:
        response = user_client.put(
            "/users/children-images/1",
            files={"file": ("filename", f, "image/png")},
        )

    # delete the image
    response = user_client.delete("/users/children-images/1")
    assert response.status_code == 200
    assert not (children_dir / "1.jpg").is_file()
    assert user_client.get("/users/children/").json()[0]["has_image"] is False
    assert user_client.get("/users/children-images/1").status_code == 404


def test_get_milestone_answers_child1_user_does_not_own_child(user_client2: TestClient):
    response = user_client2.get("/users/milestone-answers/1")
    assert response.status_code == 404


def test_get_milestone_answers_child8_child_does_not_exist(admin_client: TestClient):
    response = admin_client.get("/users/milestone-answers/8")
    assert response.status_code == 404


def test_get_milestone_answers_child3_current_answer_session(
    admin_client: TestClient,
):
    response = admin_client.get("/users/milestone-answers/3")
    assert response.status_code == 200
    assert response.json()["id"] == 6
    assert response.json()["child_id"] == 3
    assert response.json()["answers"] == {
        "5": {
            "milestone_id": 5,
            "answer": -1,
            "answered_at": None,
        },
    }
    assert _is_approx_now(response.json()["created_at"])
    created_at = datetime.datetime.fromisoformat(response.json()["created_at"])
    deadline = datetime.datetime.fromisoformat(response.json()["deadline"])
    assert deadline == created_at + app_settings.milestone_answer_session_duration


def test_new_milestone_round_copies_scores_from_before_timestamps_were_recorded(
    user_client: TestClient,
):
    response = user_client.get("/users/milestone-answers/1")
    assert response.status_code == 200
    assert response.json()["child_id"] == 1
    assert _is_approx_now(response.json()["created_at"])
    assert response.json()["completed_at"] is None
    assert response.json()["answers"] == {
        "1": {
            "milestone_id": 1,
            "answer": 2,
            "answered_at": None,
        },
        "2": {
            "milestone_id": 2,
            "answer": 0,
            "answered_at": None,
        },
    }


def test_new_milestone_round_prefers_the_latest_saved_answer(
    user_client: TestClient, session: Session
):
    older = session.get(MilestoneAnswerSession, 2)
    latest = session.get(MilestoneAnswerSession, 4)
    assert older is not None and latest is not None
    older.created_at = latest.created_at - datetime.timedelta(days=1)
    latest.answers[1].answered_at = latest.created_at + datetime.timedelta(days=1)
    older.answers[1].answered_at = latest.created_at + datetime.timedelta(days=4)
    assert older.answers[1].answer != latest.answers[1].answer
    session.commit()

    response = user_client.get("/users/milestone-answers/1")
    assert response.status_code == 200
    assert response.json()["answers"]["1"]["answer"] == older.answers[1].answer


def test_new_milestone_round_prefers_the_later_round_for_answers_saved_together(
    user_client: TestClient, session: Session
):
    older = session.get(MilestoneAnswerSession, 2)
    latest = session.get(MilestoneAnswerSession, 4)
    assert older is not None and latest is not None
    saved_at = latest.created_at + datetime.timedelta(days=1)
    latest.answers[1].answered_at = saved_at
    older.answers[1].answered_at = saved_at
    assert older.answers[1].answer != latest.answers[1].answer
    session.commit()

    response = user_client.get("/users/milestone-answers/1")
    assert response.status_code == 200
    assert response.json()["answers"]["1"]["answer"] == latest.answers[1].answer


def test_update_milestone_answer_no_current_answer_session(
    user_client: TestClient, session: Session
):
    current_answer_session = user_client.get("/users/milestone-answers/2").json()
    assert current_answer_session["child_id"] == 2
    assert current_answer_session["completed_at"] is None
    assert current_answer_session["can_complete"] is False
    # a new answer session is created with id 100 (id 99 is the last one in the db)
    assert current_answer_session["id"] == 100
    # child 2 is 20 months old, so relevant milestones are
    # 3 (18 +/- 8)
    # 4 (24 +/- 10)
    # 5 (30 +/- 12)
    # all initially unanswered
    assert sorted(current_answer_session["answers"].keys()) == ["3", "4", "5"]
    assert current_answer_session["answers"]["3"]["answer"] == -1
    assert current_answer_session["answers"]["4"]["answer"] == -1
    assert current_answer_session["answers"]["5"]["answer"] == -1

    # answer milestone 4
    new_answer_4 = {
        "milestone_id": 4,
        "answer": 2,
    }
    response = user_client.put(
        f"/users/milestone-answers/{current_answer_session['id']}", json=new_answer_4
    )
    assert response.status_code == 200
    saved_answer_4 = response.json()["answer"]
    assert saved_answer_4 == {
        **new_answer_4,
        "answered_at": saved_answer_4["answered_at"],
    }
    assert _is_approx_now(saved_answer_4["answered_at"])
    assert response.json()["session_completed"] is False
    # check that the answer session is still the same one
    new_answer_session = user_client.get("/users/milestone-answers/2").json()
    assert new_answer_session["id"] == 100
    assert new_answer_session["answers"]["4"] == saved_answer_4
    incomplete = user_client.post("/users/milestone-answers/100/complete")
    assert incomplete.status_code == 409

    # answer milestone 5
    new_answer_5 = {
        "milestone_id": 5,
        "answer": 3,
    }
    response = user_client.put(
        f"/users/milestone-answers/{current_answer_session['id']}", json=new_answer_5
    )
    assert response.status_code == 200
    saved_answer_5 = response.json()["answer"]
    assert saved_answer_5 == {
        **new_answer_5,
        "answered_at": saved_answer_5["answered_at"],
    }
    assert _is_approx_now(saved_answer_5["answered_at"])
    assert response.json()["session_completed"] is False
    # check that the answer session is still the same one
    new_answer_session = user_client.get("/users/milestone-answers/2").json()
    assert new_answer_session["id"] == 100
    assert new_answer_session["answers"]["5"] == saved_answer_5

    # answer the final milestone in the session
    new_answer_3 = {
        "milestone_id": 3,
        "answer": 1,
    }
    response = user_client.put(
        f"/users/milestone-answers/{current_answer_session['id']}", json=new_answer_3
    )
    assert response.status_code == 200
    saved_answer_3 = response.json()["answer"]
    assert saved_answer_3 == {
        **new_answer_3,
        "answered_at": saved_answer_3["answered_at"],
    }
    assert _is_approx_now(saved_answer_3["answered_at"])
    assert response.json()["session_completed"] is False
    ready_round = user_client.get("/users/milestone-answers/2").json()
    assert ready_round["id"] == 100
    assert ready_round["can_complete"] is True
    assert ready_round["completed_at"] is None
    completed_sessions = user_client.get("/users/milestone-answers-sessions/2")
    assert completed_sessions.status_code == 200
    assert completed_sessions.json() == {}
    completion = user_client.post("/users/milestone-answers/100/complete")
    assert completion.status_code == 200
    assert completion.json()["can_complete"] is False
    completed_at = completion.json()["completed_at"]
    assert _is_approx_now(completed_at)
    retry = user_client.post("/users/milestone-answers/100/complete")
    assert retry.status_code == 200
    assert retry.json()["completed_at"] == completed_at
    # modify milestone 3 relevant ages so that it is no longer relevant for a 20 month old child
    milestone3 = session.get(Milestone, 3)
    assert milestone3 is not None
    milestone3.relevant_age_min = 21
    milestone3.relevant_age_max = 25
    session.add(milestone3)
    session.commit()
    # check that we get a new answer session
    new_answer_session = user_client.get("/users/milestone-answers/2").json()
    assert new_answer_session["id"] == 101
    # milestone 3 is still included because it was previously asked and not achieved, even though it is no longer relevant for the child's age
    # milestone 5 would be age relevant but was already achieved in the previous session, so is not included
    assert new_answer_session["answers"] == {"3": saved_answer_3, "4": saved_answer_4}
    assert new_answer_session["completed_at"] is None
    assert new_answer_session["can_complete"] is True
    assert set(user_client.get("/users/milestone-answers-sessions/2").json()) == {"100"}

    response = user_client.put(
        "/users/milestone-answers/101", json={"milestone_id": 4, "answer": 1}
    )
    assert response.status_code == 200
    assert response.json()["session_completed"] is False
    assert set(user_client.get("/users/milestone-answers-sessions/2").json()) == {"100"}
    completion = user_client.post("/users/milestone-answers/101/complete")
    assert completion.status_code == 200
    completed_round = user_client.get("/users/milestone-answers-sessions/2").json()[
        "101"
    ]
    assert completed_round["answers"]["3"] == saved_answer_3
    assert completed_round["answers"]["4"] == response.json()["answer"]


def test_update_milestone_answer_update_existing_answer(user_client: TestClient):
    current_answer_session = user_client.get("/users/milestone-answers/2").json()
    assert current_answer_session["answers"]["3"] == {
        "milestone_id": 3,
        "answer": -1,
        "answered_at": None,
    }
    path = f"/users/milestone-answers/{current_answer_session['id']}"
    answered_dates = []
    for score in (1, 2, 2):
        answer = {"milestone_id": 3, "answer": score}
        response = user_client.put(path, json=answer)
        assert response.status_code == 200
        assert response.json()["session_completed"] is False
        saved_answer = response.json()["answer"]
        assert saved_answer == {**answer, "answered_at": saved_answer["answered_at"]}
        answered_dates.append(
            datetime.datetime.fromisoformat(saved_answer["answered_at"])
        )
    assert answered_dates[0] < answered_dates[1] < answered_dates[2]
    assert (
        user_client.get("/users/milestone-answers/2").json()["answers"]["3"]
        == saved_answer
    )


def test_new_milestone_round_copies_answers_from_expired_unfinished_rounds(
    user_client: TestClient, session: Session, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(app_settings, "MILESTONE_ANSWER_SESSION_DURATION_DAYS", 1)
    path = "/users/milestone-answers/2"
    response = user_client.get(path)
    assert response.status_code == 200
    first_round = response.json()
    first_round_id = first_round["id"]
    response = user_client.put(
        f"/users/milestone-answers/{first_round_id}",
        json={"milestone_id": 3, "answer": 0},
    )
    assert response.status_code == 200
    assert response.json()["session_completed"] is False

    # Simulate time passing beyond the end of the observation window.
    first_session = session.get(MilestoneAnswerSession, first_round_id)
    assert first_session is not None
    first_session.created_at = datetime.datetime.now(datetime.UTC) - datetime.timedelta(
        days=2
    )
    answered_at = first_session.created_at + datetime.timedelta(hours=1)
    first_session.answers[3].answered_at = answered_at
    session.commit()

    response = user_client.get(path)
    assert response.status_code == 200
    new_round = response.json()
    assert new_round["id"] != first_round_id
    copied_answer = new_round["answers"]["3"]
    assert copied_answer["answer"] == 0
    assert datetime.datetime.fromisoformat(copied_answer["answered_at"]) == answered_at
    assert new_round["answers"]["4"]["answer"] == -1
    completed_rounds = user_client.get("/users/milestone-answers-sessions/2")
    assert completed_rounds.status_code == 200
    assert completed_rounds.json() == {}
    expired = user_client.post(f"/users/milestone-answers/{first_round_id}/complete")
    assert expired.status_code == 409


@pytest.mark.parametrize("attempt_late_save", [False, True])
def test_fully_answered_round_completes_at_its_deadline(
    user_client: TestClient, session: Session, attempt_late_save: bool
):
    current = user_client.get("/users/milestone-answers/1").json()
    assert current["can_complete"] is True  # All scores were carried forward.
    assert current["completed_at"] is None
    session_id = current["id"]
    answer_session = session.get(MilestoneAnswerSession, session_id)
    assert answer_session is not None
    deadline = datetime.datetime.now(datetime.UTC) - datetime.timedelta(days=1)
    answer_session.created_at = (
        deadline - app_settings.milestone_answer_session_duration
    )
    session.commit()

    if attempt_late_save:
        late_save = user_client.put(
            f"/users/milestone-answers/{session_id}",
            json={"milestone_id": 1, "answer": 3},
        )
        assert late_save.status_code == 401

    completed_rounds = user_client.get("/users/milestone-answers-sessions/1")
    assert completed_rounds.status_code == 200
    completed_round = completed_rounds.json()[str(session_id)]
    assert datetime.datetime.fromisoformat(completed_round["completed_at"]) == deadline
    assert completed_round["can_complete"] is False
    assert completed_round["answers"] == current["answers"]
    session.refresh(answer_session)
    assert answer_session.expired


def test_deleted_child_answer_sessions_are_inaccessible(user_client: TestClient):
    current = user_client.get("/users/milestone-answers/1").json()
    milestone_id = next(iter(current["answers"]))
    assert user_client.get("/users/feedback/answersession=1/summary").status_code == 200

    assert user_client.delete("/users/children/1?dry_run=false").status_code == 200

    save = user_client.put(
        f"/users/milestone-answers/{current['id']}",
        json={"milestone_id": int(milestone_id), "answer": 3},
    )
    assert save.status_code == 404
    complete = user_client.post(f"/users/milestone-answers/{current['id']}/complete")
    assert complete.status_code == 404
    assert user_client.get("/users/milestone-answers-sessions/1").status_code == 404
    for path in [
        "/users/feedback/answersession=1",
        "/users/feedback/answersession=1/summary",
        "/users/feedback/answersession=1/detailed",
    ]:
        assert user_client.get(path).status_code == 404


def test_empty_round_cannot_complete(user_client: TestClient, session: Session):
    current = user_client.get("/users/milestone-answers/2").json()
    answer_session = session.get(MilestoneAnswerSession, current["id"])
    assert answer_session is not None
    for answer in answer_session.answers.values():
        session.delete(answer)
    session.commit()
    assert user_client.get("/users/milestone-answers/2").json()["can_complete"] is False
    incomplete = user_client.post(f"/users/milestone-answers/{current['id']}/complete")
    assert incomplete.status_code == 409


@pytest.mark.parametrize("invalid_answer", [-1, 4, 2**31])
def test_update_milestone_answer_rejects_out_of_range_answer(
    user_client: TestClient, invalid_answer: int
):
    current_answer_session = user_client.get("/users/milestone-answers/2").json()
    response = user_client.put(
        f"/users/milestone-answers/{current_answer_session['id']}",
        json={"milestone_id": 3, "answer": invalid_answer},
    )

    assert response.status_code == 422
    saved_answer = user_client.get("/users/milestone-answers/2").json()["answers"]["3"]
    assert saved_answer["answer"] == -1
    assert saved_answer["answered_at"] is None


def test_update_milestone_answer_invalid_user(research_client: TestClient):
    response = research_client.put(
        "/users/milestone-answers/1", json={"milestone_id": 1, "answer": 2}
    )
    assert response.status_code == 401


def test_update_milestone_answer_invalid_answer_session(user_client: TestClient):
    response = user_client.put(
        "/users/milestone-answers/16", json={"milestone_id": 1, "answer": 2}
    )
    assert response.status_code == 404


def test_get_current_user_answers_works(user_client: TestClient):
    response = user_client.get("/users/user-answers/")
    assert response.status_code == 200
    assert response.json() == [
        {"answer": "lorem ipsum", "additional_answer": None, "question_id": 1},
        {"answer": "other", "additional_answer": "dolor sit", "question_id": 2},
    ]


def test_get_current_user_answers_invalid_user(public_client: TestClient):
    response = public_client.get("/users/user_answers/")
    assert response.status_code == 401


def test_update_current_user_answers_prexisting(user_client: TestClient):
    publicanswers = [
        {
            "answer": "other",
            "question_id": 1,
            "additional_answer": "dolor",
        },
        {
            "answer": "amet",
            "question_id": 2,
            "additional_answer": None,
        },
    ]

    response = user_client.put(
        "/users/user-answers/",
        json=publicanswers,
    )
    assert response.status_code == 200
    assert response.json() == publicanswers

    response = user_client.get("/users/user-answers/")
    assert response.status_code == 200
    assert response.json() == publicanswers


def test_update_current_user_answers_no_prexisting(user_client2: TestClient):
    publicanswers = [
        {
            "answer": "other",
            "question_id": 1,
            "additional_answer": "dolor",
        },
        {
            "answer": "amet",
            "question_id": 2,
            "additional_answer": None,
        },
    ]

    response = user_client2.put(
        "/users/user-answers/",
        json=publicanswers,
    )

    assert response.status_code == 200
    assert response.json() == publicanswers

    response = user_client2.get("/users/user-answers/")
    assert response.status_code == 200
    assert response.json() == publicanswers


def test_get_current_child_answers_works(user_client: TestClient):
    response = user_client.get("/users/children-answers/1")
    assert response.status_code == 200
    assert response.json() == {
        "1": {
            "answer": "a",
            "question_id": 1,
            "additional_answer": None,
        },
        "2": {
            "answer": "other",
            "question_id": 2,
            "additional_answer": "apple",
        },
    }


def test_get_current_child_answers_invalid_child(user_client: TestClient):
    response = user_client.get("/users/children-answers/5")
    assert response.status_code == 404


def test_get_current_child_answers_invalid_user(public_client: TestClient):
    response = public_client.get("/users/children-answers/1")
    assert response.status_code == 401


def test_update_current_child_answers_prexisting(
    user_client: TestClient, child_answers: dict[str, str | int | None]
):
    response = user_client.put(
        "/users/children-answers/1",
        json=child_answers,
    )

    assert response.status_code == 200

    assert response.json() == {"ok": True}

    response = user_client.get(
        "/users/children-answers/1",
    )
    assert response.json() == child_answers


def test_update_current_child_answers_no_prexisting(
    user_client2: TestClient, child_answers: dict[str, str | int | None]
):
    response = user_client2.put(
        "/users/children-answers/2",
        json=child_answers,
    )
    assert response.status_code == 404


def test_get_summary_feedback_for_session(user_client: TestClient):
    response = user_client.get("/users/feedback/answersession=1/summary")
    assert response.status_code == 200
    # not enough samples to provide milestone group feedback
    assert response.json() == {"1": -2}


@pytest.mark.parametrize(
    "path",
    [
        "/users/feedback/answersession=1",
        "/users/feedback/answersession=1/summary",
        "/users/feedback/answersession=1/detailed",
    ],
)
def test_feedback_requires_authentication(public_client: TestClient, path: str):
    response = public_client.get(path)
    assert response.status_code == 401


@pytest.mark.parametrize(
    "path",
    [
        "/users/feedback/answersession=1",
        "/users/feedback/answersession=1/summary",
        "/users/feedback/answersession=1/detailed",
    ],
)
def test_feedback_rejects_non_owner(research_client: TestClient, path: str):
    response = research_client.get(path)
    assert response.status_code == 404


def test_get_summary_feedback_allows_admin(admin_client: TestClient):
    response = admin_client.get("/users/feedback/answersession=1/summary")
    assert response.status_code == 200


def test_get_summary_feedback_for_session_invalid(user_client: TestClient):
    response = user_client.get("/users/feedback/answersession=12/summary")
    assert response.status_code == 404


def test_get_detailed_feedback_for_session(user_client: TestClient):
    response = user_client.get("/users/feedback/answersession=1/detailed")
    assert response.status_code == 200
    assert response.json() == {"1": {"1": 0, "2": 1}}


def test_get_detailed_feedback_for_session_invalid(user_client: TestClient):
    response = user_client.get("/users/feedback/answersession=12/detailed")
    assert response.status_code == 404


def test_get_milestone_answer_sessions_for_statistics(user_client: TestClient):
    response = user_client.get("/users/milestone-answers-sessions/2")
    assert response.status_code == 200
    # child 2 has no answer sessions
    assert response.json() == {}

    response = user_client.get("/users/milestone-answers-sessions/1")
    assert response.status_code == 200
    # child 1 has 3 completed answer sessions with ids 1, 2 & 4
    assert sorted(response.json().keys()) == ["1", "2", "4"]
