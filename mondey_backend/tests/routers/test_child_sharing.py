from __future__ import annotations

import csv
import io
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlmodel import select

from mondey_backend.dependencies import current_active_researcher
from mondey_backend.dependencies import current_active_user
from mondey_backend.models.children import Child
from mondey_backend.models.children import ChildObserver
from mondey_backend.models.children import IndependentChildLink
from mondey_backend.models.milestones import MilestoneAnswer
from mondey_backend.models.milestones import MilestoneAnswerSession
from mondey_backend.models.users import UserRead
from mondey_backend.routers.utils import child_image_path
from mondey_backend.routers.utils import delete_users_mondey_data


def as_user(app: FastAPI, user: UserRead) -> TestClient:
    app.dependency_overrides[current_active_user] = lambda: user
    return TestClient(app)


def invite(client: TestClient, email: str, kind: str = "shared") -> None:
    response = client.post(
        "/users/children/1/invitations", json={"email": email, "kind": kind}
    )
    assert response.status_code == 204, response.text


def accept(client: TestClient) -> str:
    (invitation,) = client.get("/users/child-sharing/").json()["invitations"]
    path = f"/users/child-invitations/{invitation['id']}/respond"
    assert client.post(path, json={"action": "accept"}).status_code == 204
    return path


def test_shared_round_access_and_attribution(app, session, active_user, active_user2):
    owner = as_user(app, active_user)
    invite(owner, active_user2.email)
    observer = as_user(app, active_user2)
    assert observer.get("/users/children/1").status_code == 404
    accept(observer)
    assert [row["id"] for row in observer.get("/users/children/").json()] == [1]
    assert observer.delete("/users/children/1?dry_run=false").status_code == 403
    assert (
        observer.post(
            "/users/children/1/invitations",
            json={
                "email": "research@mondey.de",
                "kind": "shared",
            },
        ).status_code
        == 403
    )
    round_data = observer.get("/users/milestone-answers/1").json()
    round_id = round_data["id"]
    path = f"/users/milestone-answers/{round_id}"
    assert observer.put(path, json={"milestone_id": 1, "answer": 1}).status_code == 200

    owner = as_user(app, active_user)
    assert owner.get("/users/milestone-answers/1").json()["id"] == round_id
    assert (
        owner.put(path, json={"milestone_id": 1, "answer": 2}).json()["answer"][
            "answer"
        ]
        == 2
    )
    assert owner.post(f"{path}/complete").status_code == 200
    session.expire_all()
    answer = session.get(MilestoneAnswer, (round_id, 1))
    original_timestamp = answer.answered_at
    assert answer.user_id == active_user.id
    assert session.get(MilestoneAnswerSession, round_id).user_id == active_user2.id

    observer = as_user(app, active_user2)
    assert str(round_id) in observer.get("/users/milestone-answers-sessions/1").json()
    next_id = observer.get("/users/milestone-answers/1").json()["id"]
    carried = session.get(MilestoneAnswer, (next_id, 1))
    assert (carried.answer, carried.user_id, carried.answered_at) == (
        2,
        active_user.id,
        original_timestamp,
    )

    owner = as_user(app, active_user)
    response = owner.delete(f"/users/children/1/observers/{active_user2.id}")
    assert response.json() == {"child_deleted": False}
    observer = as_user(app, active_user2)
    assert observer.get("/users/milestone-answers-sessions/1").status_code == 404
    assert (
        observer.put(
            f"/users/milestone-answers/{next_id}", json={"milestone_id": 1, "answer": 3}
        ).status_code
        == 401
    )


def test_independent_invitation_copies_child_once(
    app, session, active_user, active_user2
):
    child = session.get(Child, 1)
    child.has_image = True
    session.commit()
    source_photo = child_image_path(1)
    source_photo.parent.mkdir(parents=True, exist_ok=True)
    source_photo.write_bytes(b"source photo")
    owner = as_user(app, active_user)
    source_answers = owner.get("/users/children-answers/1").json()
    invite(owner, active_user2.email, "independent")

    observer = as_user(app, active_user2)
    response_path = accept(observer)
    assert observer.post(response_path, json={"action": "accept"}).status_code == 204
    (copy,) = observer.get("/users/children/").json()
    copy_id = copy["id"]
    assert copy_id != 1 and copy["name"] == child.name and copy["has_image"]
    assert child_image_path(copy_id).read_bytes() == source_photo.read_bytes()
    assert observer.get(f"/users/children-answers/{copy_id}").json() == source_answers
    assert observer.get(f"/users/milestone-answers-sessions/{copy_id}").json() == {}
    assert observer.get("/users/children/1").status_code == 404
    assert session.get(IndependentChildLink, (1, copy_id)) is not None
    assert (
        observer.delete(f"/users/children/{copy_id}?dry_run=false").json()[
            "pending_approval"
        ]
        is False
    )
    assert session.exec(select(IndependentChildLink)).all() == []
    assert session.get(Child, 1) is not None and source_photo.is_file()


def test_shared_child_requires_current_observers_approval(
    app, session, active_user, active_user2, active_research_user
):
    owner = as_user(app, active_user)
    invite(owner, active_user2.email)
    invite(owner, active_research_user.email)
    accept(as_user(app, active_user2))
    accept(as_user(app, active_research_user))

    owner = as_user(app, active_user)
    assert owner.delete("/users/children/1?dry_run=false").json()["pending_approval"]
    observer = as_user(app, active_user2)
    (pending,) = observer.get("/users/child-sharing/").json()["deletion_requests"]
    path = f"/users/child-deletion-requests/{pending['id']}/approve"
    assert observer.post(path).status_code == 204
    assert session.get(Child, 1) is not None

    owner = as_user(app, active_user)
    # the owner can't revoke their own access, which would drop their approval
    assert (
        owner.delete(f"/users/children/1/observers/{active_user.id}").status_code == 400
    )
    assert session.get(Child, 1) is not None
    # revoking the last observer who hasn't approved completes the deletion
    response = owner.delete(f"/users/children/1/observers/{active_research_user.id}")
    assert response.json() == {"child_deleted": True}
    session.expire_all()
    assert session.get(Child, 1) is None


def test_observer_account_deletion_completes_pending_child_deletion(
    app, session, active_user, active_user2, active_research_user
):
    owner = as_user(app, active_user)
    invite(owner, active_user2.email)
    invite(owner, active_research_user.email)
    accept(as_user(app, active_user2))
    accept(as_user(app, active_research_user))

    owner = as_user(app, active_user)
    assert owner.delete("/users/children/1?dry_run=false").json()["pending_approval"]
    observer = as_user(app, active_user2)
    (pending,) = observer.get("/users/child-sharing/").json()["deletion_requests"]
    path = f"/users/child-deletion-requests/{pending['id']}/approve"
    assert observer.post(path).status_code == 204

    delete_users_mondey_data(
        session, active_research_user.id, active_research_user.email
    )
    session.expire_all()
    assert session.get(Child, 1) is None


def test_research_export_uses_owner_and_filters_observer_questionnaires(
    app, session, active_user, active_user2, active_research_user
):
    owner = as_user(app, active_user)
    invite(owner, active_user2.email)
    accept(as_user(app, active_user2))
    round_data = session.get(MilestoneAnswerSession, 1)
    round_data.user_id = active_user2.id
    session.add(IndependentChildLink(child_id_a=1, child_id_b=3))
    session.commit()

    researcher = as_user(app, active_research_user)
    app.dependency_overrides[current_active_researcher] = lambda: active_research_user
    data = [
        json.loads(line) for line in researcher.get("/research/data/").text.splitlines()
    ]
    rows = data[-1]["data"]
    (child_id,) = {row["child_id"] for row in rows}
    assert child_id != "1" and len(rows) == 3

    def table(name: str):
        response = researcher.get(f"/research/observer-data/{name}")
        assert response.status_code == 200, response.text
        return list(csv.DictReader(io.StringIO(response.text)))

    memberships = table("child_observers")
    assert {row["child_id"] for row in memberships} == {child_id}
    assert len(memberships) == 2
    (owner_id,) = [
        row["observer_id"] for row in memberships if row["is_owner"] == "True"
    ]
    assert [row["observer_id"] for row in table("observer_answers")] == [owner_id]
    assert table("independent_child_links") == []

    full_access = active_research_user.model_copy(update={"full_data_access": True})
    app.dependency_overrides[current_active_user] = lambda: full_access
    app.dependency_overrides[current_active_researcher] = lambda: full_access
    all_rows = [
        json.loads(line) for line in researcher.get("/research/data/").text.splitlines()
    ][-1]["data"]
    visible_ids = {row["child_id"] for row in all_rows}
    (link,) = table("independent_child_links")
    assert {link["child_id_a"], link["child_id_b"]}.issubset(visible_ids)


def test_invitation_does_not_reveal_whether_an_account_exists(
    app, session, active_user, active_user2
):
    owner = as_user(app, active_user)
    invite(owner, "Nobody@Example.com")
    invite(owner, f"  {active_user2.email.upper()} ")
    sharing = owner.get("/users/children/1/sharing").json()
    assert [row["email"] for row in sharing["invitations"]] == [
        "nobody@example.com",
        active_user2.email.lower(),
    ]
    for email in ("nobody@example.com", active_user2.email):
        response = owner.post(
            "/users/children/1/invitations", json={"email": email, "kind": "shared"}
        )
        assert response.status_code == 409
    response = owner.post(
        "/users/children/1/invitations",
        json={"email": active_user.email, "kind": "shared"},
    )
    assert response.status_code == 409

    # the invitation matching the account's address reaches it
    accept(as_user(app, active_user2))
    assert session.get(ChildObserver, (1, active_user2.id)) is not None


def test_pending_invitation_survives_recipient_account_deletion(
    app, session, active_user, active_user2
):
    owner = as_user(app, active_user)
    invite(owner, active_user2.email)
    delete_users_mondey_data(session, active_user2.id, active_user2.email)
    owner = as_user(app, active_user)
    sharing = owner.get("/users/children/1/sharing").json()
    assert [row["email"] for row in sharing["invitations"]] == [
        active_user2.email.lower()
    ]
