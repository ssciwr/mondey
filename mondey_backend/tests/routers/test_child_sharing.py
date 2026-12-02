from __future__ import annotations

import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from mondey_backend.dependencies import current_active_researcher
from mondey_backend.dependencies import current_active_user
from mondey_backend.models.children import Child
from mondey_backend.models.children import ChildObserver
from mondey_backend.models.children import IndependentChildLink
from mondey_backend.models.milestones import MilestoneAnswer
from mondey_backend.models.milestones import MilestoneAnswerSession
from mondey_backend.models.users import UserRead
from mondey_backend.routers.utils import child_image_path
from mondey_backend.routers.utils import remove_users_children


@pytest.fixture(autouse=True)
def sent_invitation_emails(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    sent: list[tuple[str, str]] = []
    monkeypatch.setattr(
        "mondey_backend.routers.child_sharing.send_child_invitation_email",
        lambda email, sender_email: sent.append((email, sender_email)),
    )
    return sent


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
    # the observer sees who shared the child with them, but not its other observers
    sharing = observer.get("/users/children/1/sharing").json()
    assert sharing["owner_email"] == active_user.email
    assert not sharing["is_owner"] and sharing["observers"] == []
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
    assert response.status_code == 204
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
    response = observer.delete(f"/users/children/{copy_id}?dry_run=false")
    assert response.status_code == 200
    # the deleted copy and its link to the original are retained for research
    session.expire_all()
    assert session.get(IndependentChildLink, (1, copy_id)) is not None
    assert session.get(Child, copy_id).deleted_at is not None
    assert not child_image_path(copy_id).exists()
    assert session.get(Child, 1).deleted_at is None and source_photo.is_file()


def test_observer_deleting_shared_child_only_removes_their_access(
    app, session, active_user, active_user2
):
    owner = as_user(app, active_user)
    invite(owner, active_user2.email)
    observer = as_user(app, active_user2)
    accept(observer)

    response = observer.delete("/users/children/1?dry_run=false")
    assert response.status_code == 200, response.text
    assert observer.get("/users/children/").json() == []
    assert observer.get("/users/children/1").status_code == 404
    session.expire_all()
    child = session.get(Child, 1)
    assert child.deleted_at is None and child.user_id == active_user.id
    assert session.get(ChildObserver, (1, active_user2.id)) is None
    owner = as_user(app, active_user)
    assert owner.get("/users/children/1/sharing").json()["observers"] == []


def test_owner_deleting_shared_child_must_choose_an_inheritor(
    app, session, active_user, active_user2, active_research_user
):
    owner = as_user(app, active_user)
    invite(owner, active_user2.email)
    invite(owner, active_research_user.email)
    accept(as_user(app, active_user2))
    accept(as_user(app, active_research_user))
    owner = as_user(app, active_user)
    invite(owner, "pending@example.com")

    # the dry run works without an inheritor, deleting does not
    assert owner.delete("/users/children/1").status_code == 200
    assert owner.delete("/users/children/1?dry_run=false").status_code == 409
    # the inheritor must be an observer of the child
    response = owner.delete("/users/children/1?dry_run=false&inheritor_id=9999")
    assert response.status_code == 409
    session.expire_all()
    assert session.get(Child, 1).user_id == active_user.id

    response = owner.delete(
        f"/users/children/1?dry_run=false&inheritor_id={active_user2.id}"
    )
    assert response.status_code == 200, response.text
    assert owner.get("/users/children/1").status_code == 404
    session.expire_all()
    child = session.get(Child, 1)
    assert child.deleted_at is None and child.user_id == active_user2.id
    assert session.get(ChildObserver, (1, active_user2.id)) is None
    assert session.get(ChildObserver, (1, active_research_user.id)) is not None

    # the new owner manages the remaining observer, and the old owner's
    # pending invitation is withdrawn
    inheritor = as_user(app, active_user2)
    sharing = inheritor.get("/users/children/1/sharing").json()
    assert sharing["is_owner"] and sharing["invitations"] == []
    assert [row["user_id"] for row in sharing["observers"]] == [active_research_user.id]

    # the child is only deleted once nobody has access to it any more
    observer = as_user(app, active_research_user)
    assert observer.delete("/users/children/1?dry_run=false").status_code == 200
    session.expire_all()
    assert session.get(Child, 1).deleted_at is None
    inheritor = as_user(app, active_user2)
    assert inheritor.delete("/users/children/1?dry_run=false").status_code == 200
    session.expire_all()
    assert session.get(Child, 1).deleted_at is not None


def test_owner_account_deletion_transfers_shared_child_to_chosen_inheritor(
    app, session, active_user, active_user2, active_research_user
):
    owner = as_user(app, active_user)
    invite(owner, active_user2.email)
    accept(as_user(app, active_user2))
    invite(as_user(app, active_user), active_research_user.email)
    accept(as_user(app, active_research_user))

    remove_users_children(
        session, active_user.id, active_user.email, {1: active_research_user.id}
    )
    session.expire_all()
    child = session.get(Child, 1)
    assert child.deleted_at is None and child.user_id == active_research_user.id
    assert session.get(ChildObserver, (1, active_user2.id)) is not None


def test_research_export_lists_round_observers_and_filters_questionnaires(
    app, session, active_user, active_user2, active_research_user
):
    owner = as_user(app, active_user)
    invite(owner, active_user2.email)
    accept(as_user(app, active_user2))
    # the observer started round 1, and the owner saved one of its ratings
    round_data = session.get(MilestoneAnswerSession, 1)
    round_data.user_id = active_user2.id
    session.get(MilestoneAnswer, (1, 1)).user_id = active_user.id
    session.add(IndependentChildLink(child_id_a=1, child_id_b=3))
    session.commit()

    researcher = as_user(app, active_research_user)
    app.dependency_overrides[current_active_researcher] = lambda: active_research_user

    def export():
        response = researcher.get("/research/data/")
        return json.loads(response.text.splitlines()[-1])

    rows = export()["data"]
    (child_id,) = {row["child_id"] for row in rows}
    assert child_id == 1 and len(rows) == 3

    def table(name: str):
        observer_table = export()["observerTables"][name]
        return [
            dict(zip(observer_table["columns"], row, strict=True))
            for row in observer_table["data"]
        ]

    def round_observers():
        return {
            (row["child_id"], row["answer_session_id"], row["observer_id"])
            for row in table("answer_session_observers")
        }

    observers = round_observers()
    assert {child for child, _, _ in observers} == {1}
    round_1_observers = {
        observer for _, round_id, observer in observers if round_id == 1
    }
    assert round_1_observers == {active_user.id, active_user2.id}
    # only the questionnaires of the researcher's group are exported
    (owner_answers,) = table("observer_answers")
    assert owner_answers["observer_id"] in round_1_observers

    # leaving the child doesn't change who observed its rounds
    owner = as_user(app, active_user)
    response = owner.delete(f"/users/children/1/observers/{active_user2.id}")
    assert response.status_code == 204
    researcher = as_user(app, active_research_user)
    assert round_observers() == observers
    assert table("independent_child_links") == []

    full_access = active_research_user.model_copy(update={"full_data_access": True})
    app.dependency_overrides[current_active_user] = lambda: full_access
    app.dependency_overrides[current_active_researcher] = lambda: full_access
    visible_ids = {row["child_id"] for row in export()["data"]}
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
    remove_users_children(session, active_user2.id, active_user2.email)
    owner = as_user(app, active_user)
    sharing = owner.get("/users/children/1/sharing").json()
    assert [row["email"] for row in sharing["invitations"]] == [
        active_user2.email.lower()
    ]


def test_invitation_emails_only_existing_accounts(
    app, active_user, active_user2, sent_invitation_emails
):
    sent = sent_invitation_emails
    owner = as_user(app, active_user)
    invite(owner, "nobody@example.com")
    assert sent == []
    invite(owner, active_user2.email.upper(), "independent")
    assert sent == [(active_user2.email, active_user.email)]
