from __future__ import annotations

import httpx
import pytest
from fastapi import FastAPI
from fastapi_users.password import PasswordHelper
from sqlalchemy import select as sa_select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Session
from sqlmodel import col
from sqlmodel import select

from mondey_backend.models.children import Child
from mondey_backend.models.children import ChildObserver
from mondey_backend.models.milestones import MilestoneAnswer
from mondey_backend.models.milestones import MilestoneAnswerSession
from mondey_backend.models.questions import ChildAnswer
from mondey_backend.models.questions import UserAnswer
from mondey_backend.models.users import AccessToken
from mondey_backend.models.users import User
from mondey_backend.routers.utils import child_image_path
from mondey_backend.statistics import get_test_account_user_ids
from mondey_backend.users import is_test_account_user

PASSWORD = "correct horse battery staple"
# the user fixture with children and answers in the test database
USER_ID = 3
# the test account user fixture with a child and answers in the test database
TEST_ACCOUNT_USER_ID = 5


async def _set_password(user_session: AsyncSession, user_id: int) -> User:
    user = await user_session.get(User, user_id)
    assert user is not None
    user.hashed_password = PasswordHelper().hash(PASSWORD)
    await user_session.commit()
    return user


@pytest.mark.asyncio
async def test_delete_owner_transfers_shared_child_to_chosen_inheritor(
    app: FastAPI,
    user_session: AsyncSession,
    session: Session,
):
    owner = await _set_password(user_session, USER_ID)
    session.add(ChildObserver(child_id=1, user_id=4))
    session.add(ChildObserver(child_id=1, user_id=2))
    answer = session.get(MilestoneAnswer, (1, 1))
    assert answer is not None
    score = answer.answer
    answer.user_id = USER_ID
    session.commit()

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="https://testserver"
    ) as client:
        assert (
            await client.post(
                "/auth/login", data={"username": owner.email, "password": PASSWORD}
            )
        ).status_code == 204
        shared = (await client.get("/users/child-sharing/owned")).json()
        assert [
            (child["id"], [observer["user_id"] for observer in child["observers"]])
            for child in shared
        ] == [(1, [2, 4])]
        # the account can't be deleted until each shared child has a new owner
        for inheritors in ({}, {1: 3}, {1: 5}):
            response = await client.request(
                "DELETE",
                "/users/me/account?dry_run=false",
                json={"password": PASSWORD, "inheritors": inheritors},
            )
            assert response.status_code == 409
            account = await user_session.get(User, USER_ID, populate_existing=True)
            assert account is not None and account.deleted_at is None
        response = await client.request(
            "DELETE",
            "/users/me/account?dry_run=false",
            json={"password": PASSWORD, "inheritors": {1: 2}},
        )

    assert (
        response.status_code == 200
        and response.json()["children"]["affectedChildren"] == 1
    )
    session.expire_all()
    child = session.get(Child, 1)
    assert child is not None and child.user_id == 2 and child.deleted_at is None
    assert session.get(ChildObserver, (1, 2)) is None
    assert session.get(ChildObserver, (1, 4)) is not None
    # the deleted account's answers are retained, with their attribution
    round_data = session.get(MilestoneAnswerSession, 1)
    assert round_data is not None and round_data.user_id == USER_ID
    retained_answer = session.get(MilestoneAnswer, (1, 1))
    assert retained_answer is not None
    assert retained_answer.user_id == USER_ID and retained_answer.answer == score
    deleted_user = await user_session.get(User, USER_ID, populate_existing=True)
    assert deleted_user is not None and deleted_user.deleted_at is not None


def _users_mondey_data(session: Session, user_id: int) -> dict[str, int]:
    child_ids = session.exec(
        select(Child.id).where(col(Child.user_id) == user_id)
    ).all()
    return {
        "children": len(child_ids),
        "answer_sessions": len(
            session.exec(
                select(MilestoneAnswerSession).where(
                    col(MilestoneAnswerSession.user_id) == user_id
                )
            ).all()
        ),
        "milestone_answers": len(
            session.exec(
                select(MilestoneAnswer)
                .join(MilestoneAnswerSession)
                .where(col(MilestoneAnswerSession.user_id) == user_id)
            ).all()
        ),
        "child_answers": len(
            session.exec(
                select(ChildAnswer).where(col(ChildAnswer.child_id).in_(child_ids))
            ).all()
        ),
        "user_answers": len(
            session.exec(
                select(UserAnswer).where(col(UserAnswer.user_id) == user_id)
            ).all()
        ),
    }


async def _login_and_delete_account(
    app: FastAPI, email: str, password: str = PASSWORD, dry_run: bool = False
) -> httpx.Response:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="https://testserver"
    ) as client:
        assert (
            await client.post(
                "/auth/login", data={"username": email, "password": PASSWORD}
            )
        ).status_code == 204
        return await client.request(
            "DELETE",
            f"/users/me/account?dry_run={str(dry_run).lower()}",
            json={"password": password},
        )


@pytest.mark.asyncio
async def test_delete_account_dry_run_deletes_nothing(
    app: FastAPI, user_session: AsyncSession, session: Session
):
    user = await _set_password(user_session, USER_ID)
    before = _users_mondey_data(session, USER_ID)
    assert before["children"] > 0

    response = await _login_and_delete_account(app, user.email, dry_run=True)

    assert response.status_code == 200
    assert response.json()["dry_run"] is True
    assert response.json()["children"]["affectedChildren"] == before["children"]
    session.expire_all()
    assert _users_mondey_data(session, USER_ID) == before
    assert await user_session.get(User, USER_ID) is not None


@pytest.mark.asyncio
async def test_delete_account_requires_correct_password(
    app: FastAPI, user_session: AsyncSession, session: Session
):
    user = await _set_password(user_session, USER_ID)
    before = _users_mondey_data(session, USER_ID)

    response = await _login_and_delete_account(
        app, user.email, password="wrong password"
    )

    assert response.status_code == 400
    session.expire_all()
    assert _users_mondey_data(session, USER_ID) == before
    assert await user_session.get(User, USER_ID) is not None


def _write_child_images(session: Session, user_id: int) -> list[int]:
    child_ids = [
        child_id
        for child_id in session.exec(
            select(Child.id).where(col(Child.user_id) == user_id)
        ).all()
        if child_id is not None
    ]
    for child_id in child_ids:
        child_image_path(child_id).write_bytes(b"not really an image")
    return child_ids


@pytest.mark.asyncio
async def test_delete_account_retains_data_and_anonymizes_account(
    app: FastAPI,
    user_session: AsyncSession,
    session: Session,
    private_dir,
    monkeypatch: pytest.MonkeyPatch,
):
    # don't send the verification email when re-registering below
    monkeypatch.setattr("mondey_backend.users.send_email", lambda msg: None)
    user = await _set_password(user_session, USER_ID)
    email = user.email
    before = _users_mondey_data(session, USER_ID)
    assert before["children"] > 0
    assert before["answer_sessions"] > 0
    assert before["milestone_answers"] > 0
    assert before["user_answers"] > 0
    child_ids = _write_child_images(session, USER_ID)

    response = await _login_and_delete_account(app, email)

    assert response.status_code == 200
    assert response.json()["dry_run"] is False

    # all the data is retained in the mondey database
    session.expire_all()
    assert _users_mondey_data(session, USER_ID) == before
    # but the children are deleted, and their names and images are removed
    for child_id in child_ids:
        child = session.get(Child, child_id)
        assert child is not None
        assert child.deleted_at is not None
        assert child.name == ""
        assert child.has_image is False
        assert not child_image_path(child_id).is_file()

    # the account is kept, but deactivated and anonymized, and its sessions are gone
    user_session.expire_all()
    deleted_user = await user_session.get(User, USER_ID)
    assert deleted_user is not None
    assert deleted_user.is_active is False
    assert deleted_user.deleted_at is not None
    assert deleted_user.email == f"deleted-{USER_ID}@deleted.mondey.example"
    assert not PasswordHelper().verify_and_update(
        PASSWORD, deleted_user.hashed_password
    )[0]
    assert deleted_user.research_group_id == 123451
    tokens = (await user_session.execute(sa_select(AccessToken))).scalars().all()
    assert [token for token in tokens if token.user_id == USER_ID] == []

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="https://testserver"
    ) as client:
        # the old credentials can no longer be used to log in
        response = await client.post(
            "/auth/login", data={"username": email, "password": PASSWORD}
        )
        assert response.status_code == 400
        # and the email address can be used to register a new account
        response = await client.post(
            "/auth/register", json={"email": email, "password": PASSWORD}
        )
        assert response.status_code == 201
        assert response.json()["id"] != USER_ID


@pytest.mark.asyncio
async def test_delete_test_account_retains_data_excluded_from_research(
    app: FastAPI, user_session: AsyncSession, session: Session
):
    user = await _set_password(user_session, TEST_ACCOUNT_USER_ID)
    before = _users_mondey_data(session, TEST_ACCOUNT_USER_ID)
    assert before["answer_sessions"] > 0
    assert TEST_ACCOUNT_USER_ID in await get_test_account_user_ids(user_session)

    response = await _login_and_delete_account(app, user.email)

    assert response.status_code == 200
    session.expire_all()
    assert _users_mondey_data(session, TEST_ACCOUNT_USER_ID) == before
    # the anonymized account is still a test account, so its data stays excluded
    user_session.expire_all()
    deleted_user = await user_session.get(User, TEST_ACCOUNT_USER_ID)
    assert deleted_user is not None
    assert deleted_user.deleted_at is not None
    assert (
        deleted_user.email == f"deleted-{TEST_ACCOUNT_USER_ID}-tester@testaccount.com"
    )
    assert is_test_account_user(deleted_user)
    assert TEST_ACCOUNT_USER_ID in await get_test_account_user_ids(user_session)


@pytest.mark.asyncio
async def test_delete_account_leaves_other_users_data_alone(
    app: FastAPI, user_session: AsyncSession, session: Session
):
    user = await _set_password(user_session, USER_ID)
    other_user_id = 1
    before_other = _users_mondey_data(session, other_user_id)
    assert before_other["children"] > 0

    response = await _login_and_delete_account(app, user.email)

    assert response.status_code == 200
    session.expire_all()
    assert _users_mondey_data(session, other_user_id) == before_other


def test_delete_account_requires_authentication(public_client):
    response = public_client.request(
        "DELETE", "/users/me/account?dry_run=false", json={"password": PASSWORD}
    )
    assert response.status_code == 401
