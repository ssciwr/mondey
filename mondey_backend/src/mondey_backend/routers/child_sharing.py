from __future__ import annotations

import datetime
import shutil
from collections.abc import Sequence
from dataclasses import dataclass
from dataclasses import field
from pathlib import Path
from typing import Literal
from typing import cast

from fastapi import APIRouter
from fastapi import BackgroundTasks
from fastapi import HTTPException
from fastapi_users.db import SQLAlchemyUserDatabase
from pydantic import BaseModel
from pydantic import EmailStr
from sqlalchemy import CursorResult
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlmodel import col
from sqlmodel import select
from starlette.concurrency import run_in_threadpool

from ..dependencies import CurrentActiveUserDep
from ..dependencies import SessionDep
from ..dependencies import UserAsyncSessionDep
from ..models.children import Child
from ..models.children import ChildBase
from ..models.children import ChildObserver
from ..models.children import ChildObserverInvitation
from ..models.children import IndependentChildLink
from ..models.children import InvitationKind
from ..models.children import InvitationStatus
from ..models.questions import ChildAnswer
from ..models.users import User
from ..users import is_test_account_user
from ..users import send_child_invitation_email
from .utils import child_image_path
from .utils import child_observer_ids
from .utils import get_db_child
from .utils import normalize_email
from .utils import owned_shared_children
from .utils import remove_observer


class CreateObserverInvitation(BaseModel):
    email: EmailStr
    kind: InvitationKind


class ObserverInvitationResponse(BaseModel):
    action: Literal["accept", "decline", "cancel"]


class SharedChildObserver(BaseModel):
    user_id: int
    email: str


class OwnedSharedChild(BaseModel):
    id: int
    name: str
    observers: list[SharedChildObserver]


class SentObserverInvitation(BaseModel):
    id: int
    email: str
    kind: InvitationKind


class ReceivedObserverInvitation(BaseModel):
    id: int
    child_name: str
    sender_email: str
    kind: InvitationKind


class ChildSharingInbox(BaseModel):
    invitations: list[ReceivedObserverInvitation]


class ChildSharingPublic(BaseModel):
    is_owner: bool
    # the email address of the child's owner, who shared it with its observers
    owner_email: str | None
    observers: list[SharedChildObserver]
    invitations: list[SentObserverInvitation]


def copy_independent_child(
    session: SessionDep, child: Child, recipient_id: int
) -> Path | None:
    assert child.id is not None
    source_photo = child_image_path(child.id)
    copy = Child.model_validate(
        child.model_dump(include=set(ChildBase.model_fields)),
        update={
            "user_id": recipient_id,
            "has_image": child.has_image and source_photo.is_file(),
        },
    )
    session.add(copy)
    session.flush()
    assert copy.id is not None
    for answer in session.exec(
        select(ChildAnswer).where(col(ChildAnswer.child_id) == child.id)
    ):
        session.add(
            ChildAnswer.model_validate(
                answer.model_dump(), update={"child_id": copy.id}
            )
        )
    first, second = sorted((child.id, copy.id))
    session.add(IndependentChildLink(child_id_a=first, child_id_b=second))
    if copy.has_image:
        destination = child_image_path(copy.id)
        try:
            shutil.copyfile(source_photo, destination)
        except OSError:
            destination.unlink(missing_ok=True)
            raise
        return destination
    return None


def create_invitation(
    session: SessionDep,
    sender: User,
    child_id: int,
    invitation: CreateObserverInvitation,
    recipient_id: int | None,
) -> None:
    """Invite an email address to observe the child.

    The response must not depend on whether the address has an account: the
    conflicts below only concern accounts the owner can already see on the
    child's sharing page.
    """
    child = get_db_child(session, sender, child_id, for_update=True, access="own")
    email = normalize_email(invitation.email)
    if email == normalize_email(sender.email) or (
        invitation.kind == "shared"
        and recipient_id is not None
        and session.get(ChildObserver, (child_id, recipient_id)) is not None
    ):
        raise HTTPException(409, "This account already has access")
    session.add(
        ChildObserverInvitation(
            child_id=child_id,
            sender_user_id=child.user_id,
            recipient_email=email,
            kind=invitation.kind,
            created_at=datetime.datetime.now(datetime.UTC),
        )
    )
    try:
        session.commit()
    except IntegrityError:
        # The unique index allows only one pending invitation per address
        session.rollback()
        raise HTTPException(409, "An invitation is already pending") from None


RESOLVED_STATUSES: dict[str, InvitationStatus] = {
    "accept": "accepted",
    "decline": "declined",
    "cancel": "cancelled",
}


def resolve_invitation(
    session: SessionDep,
    account: User,
    invitation_id: int,
    response: ObserverInvitationResponse,
) -> None:
    condition = (
        col(ChildObserverInvitation.id) == invitation_id,
        col(ChildObserverInvitation.sender_user_id) == account.id
        if response.action == "cancel"
        else col(ChildObserverInvitation.recipient_email)
        == normalize_email(account.email),
    )
    invitation = session.exec(select(ChildObserverInvitation).where(*condition)).first()
    if invitation is None:
        raise HTTPException(404, "Invitation not found")
    child_id = invitation.child_id
    child = session.get(Child, child_id, with_for_update=True)
    if child is None:
        raise HTTPException(404, "Invitation not found")
    status = RESOLVED_STATUSES[response.action]
    if response.action == "accept" and account.id == child.user_id:
        # The owner changed their email address to the invited one
        raise HTTPException(409, "This account already has access")
    now = datetime.datetime.now(datetime.UTC)
    # Claim the pending invitation before creating either kind of observation.
    # The conditional update also serializes retries on SQLite, where FOR UPDATE
    # has no effect, and makes repeating the same response a no-op.
    updated = cast(
        CursorResult,
        session.execute(
            update(ChildObserverInvitation)
            .where(*condition, col(ChildObserverInvitation.status) == "pending")
            .values(status=status, resolved_at=now)
        ),
    )
    if updated.rowcount == 0:
        saved_status = session.exec(
            select(ChildObserverInvitation.status).where(*condition)
        ).first()
        if saved_status == status:
            return
        raise HTTPException(409, "Invitation is already resolved")
    photo = None
    if response.action == "accept":
        if invitation.kind == "independent":
            photo = copy_independent_child(session, child, account.id)
        elif session.get(ChildObserver, (child_id, account.id)) is None:
            session.add(ChildObserver(child_id=child_id, user_id=account.id))
    try:
        session.commit()
    except Exception:
        if photo is not None:
            photo.unlink(missing_ok=True)
        raise


def child_sharing_inbox_rows(
    session: SessionDep, user: User
) -> Sequence[tuple[ChildObserverInvitation, str]]:
    return session.exec(
        select(ChildObserverInvitation, Child.name)
        .join(
            Child,
            col(Child.id) == col(ChildObserverInvitation.child_id),
        )
        .where(
            col(ChildObserverInvitation.status) == "pending",
            col(ChildObserverInvitation.recipient_email) == normalize_email(user.email),
        )
        .order_by(col(ChildObserverInvitation.id))
    ).all()


@dataclass
class ChildSharingRows:
    owner_id: int
    is_owner: bool
    # only filled in for the owner
    observer_ids: set[int] = field(default_factory=set)
    pending: Sequence[ChildObserverInvitation] = ()


def child_sharing_rows(
    session: SessionDep, user: User, child_id: int
) -> ChildSharingRows:
    child = get_db_child(session, user, child_id)
    rows = ChildSharingRows(owner_id=child.user_id, is_owner=child.user_id == user.id)
    if rows.is_owner:
        rows.observer_ids = child_observer_ids(session, child)
        rows.pending = session.exec(
            select(ChildObserverInvitation)
            .where(
                col(ChildObserverInvitation.child_id) == child_id,
                col(ChildObserverInvitation.status) == "pending",
            )
            .order_by(col(ChildObserverInvitation.id))
        ).all()
    return rows


async def account_emails(
    user_session: UserAsyncSessionDep, user_ids: set[int]
) -> dict[int, str]:
    if not user_ids:
        return {}
    rows = await user_session.execute(
        select(User.id, User.email).where(col(User.id).in_(user_ids))
    )
    return {user_id: email for user_id, email in rows}


def create_router() -> APIRouter:
    router = APIRouter()

    @router.get("/child-sharing/owned", response_model=list[OwnedSharedChild])
    async def get_owned_shared_children(
        session: SessionDep,
        user_session: UserAsyncSessionDep,
        current_active_user: CurrentActiveUserDep,
    ):
        """The children the user owns that others observe.

        Deleting the account requires choosing one of each child's observers to
        inherit it.
        """
        children = await run_in_threadpool(
            owned_shared_children, session, current_active_user.id
        )
        emails = await account_emails(
            user_session,
            {user_id for _, observer_ids in children for user_id in observer_ids},
        )
        return [
            OwnedSharedChild(
                id=child.id,
                name=child.name,
                observers=[
                    SharedChildObserver(user_id=user_id, email=emails[user_id])
                    for user_id in observer_ids
                    if user_id in emails
                ],
            )
            for child, observer_ids in children
            if child.id is not None
        ]

    @router.get("/child-sharing/", response_model=ChildSharingInbox)
    async def get_child_sharing_inbox(
        session: SessionDep,
        user_session: UserAsyncSessionDep,
        current_active_user: CurrentActiveUserDep,
    ):
        invitations = await run_in_threadpool(
            child_sharing_inbox_rows, session, current_active_user
        )
        emails = await account_emails(
            user_session, {invitation.sender_user_id for invitation, _ in invitations}
        )
        return ChildSharingInbox(
            invitations=[
                ReceivedObserverInvitation(
                    id=invitation.id,
                    child_name=name,
                    sender_email=emails[invitation.sender_user_id],
                    kind=invitation.kind,
                )
                for invitation, name in invitations
                if invitation.id is not None and invitation.sender_user_id in emails
            ],
        )

    @router.get("/children/{child_id}/sharing", response_model=ChildSharingPublic)
    async def get_child_sharing(
        session: SessionDep,
        user_session: UserAsyncSessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
    ):
        rows = await run_in_threadpool(
            child_sharing_rows, session, current_active_user, child_id
        )
        # observers and pending invitations are only filled in for the owner
        emails = await account_emails(user_session, rows.observer_ids | {rows.owner_id})
        return ChildSharingPublic(
            is_owner=rows.is_owner,
            owner_email=emails.get(rows.owner_id),
            observers=[
                SharedChildObserver(user_id=user_id, email=emails[user_id])
                for user_id in sorted(rows.observer_ids & emails.keys())
            ],
            invitations=[
                SentObserverInvitation(
                    id=invitation.id,
                    email=invitation.recipient_email,
                    kind=invitation.kind,
                )
                for invitation in rows.pending
                if invitation.id is not None
            ],
        )

    @router.post("/children/{child_id}/invitations", status_code=204)
    async def invite_child_observer(
        session: SessionDep,
        user_session: UserAsyncSessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
        invitation: CreateObserverInvitation,
        background_tasks: BackgroundTasks,
    ) -> None:
        recipient = await SQLAlchemyUserDatabase(user_session, User).get_by_email(
            normalize_email(invitation.email)
        )
        await run_in_threadpool(
            create_invitation,
            session,
            current_active_user,
            child_id,
            invitation,
            recipient.id if recipient is not None else None,
        )
        # The email is sent after the response, so that the response doesn't
        # reveal whether the address has an account.
        if (
            recipient is not None
            and recipient.is_active
            and recipient.is_verified
            and not is_test_account_user(recipient)
        ):
            background_tasks.add_task(
                send_child_invitation_email, recipient.email, current_active_user.email
            )

    @router.post("/child-invitations/{invitation_id}/respond", status_code=204)
    async def respond_to_child_invitation(
        session: SessionDep,
        user_session: UserAsyncSessionDep,
        current_active_user: CurrentActiveUserDep,
        invitation_id: int,
        response: ObserverInvitationResponse,
    ) -> None:
        account = await user_session.get(
            User, current_active_user.id, with_for_update=True, populate_existing=True
        )
        if account is None or not account.is_active:
            raise HTTPException(401)
        await run_in_threadpool(
            resolve_invitation, session, account, invitation_id, response
        )

    @router.delete("/children/{child_id}/observers/{observer_id}", status_code=204)
    def revoke_child_observer(
        session: SessionDep,
        current_active_user: CurrentActiveUserDep,
        child_id: int,
        observer_id: int,
    ) -> None:
        child = get_db_child(
            session, current_active_user, child_id, for_update=True, access="own"
        )
        if observer_id == child.user_id:
            raise HTTPException(400, "The owner cannot be removed as an observer")
        remove_observer(session, child, observer_id)
        session.commit()

    return router
