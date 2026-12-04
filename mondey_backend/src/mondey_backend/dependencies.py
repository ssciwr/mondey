from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi_users.router.common import ErrorModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Session

from .databases.mondey import engine as mondey_engine
from .databases.users import get_async_session
from .models.users import User
from .user_data import user_data_is_complete
from .users import fastapi_users


def get_session():
    with Session(mondey_engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]

current_active_user = fastapi_users.current_user(active=True, verified=True)

CurrentActiveUserDep = Annotated[User, Depends(current_active_user)]


def require_complete_user_data(session: SessionDep, user: CurrentActiveUserDep) -> None:
    if not user_data_is_complete(session, user.id):
        raise HTTPException(403, "USER_DATA_INCOMPLETE")


def complete_user_data_router() -> APIRouter:
    """A router for endpoints that need the user's required profile answers first."""
    return APIRouter(
        dependencies=[Depends(require_complete_user_data)],
        responses={
            403: {
                "model": ErrorModel,
                "description": "Required user data is incomplete",
            }
        },
    )


UserAsyncSessionDep = Annotated[AsyncSession, Depends(get_async_session)]


def current_active_researcher(
    user: Annotated[User, Depends(current_active_user)],
) -> User:
    if user and user.is_researcher:
        return user
    raise HTTPException(401)


ResearchDep = Depends(current_active_researcher)

CurrentActiveResearchDep = Annotated[User, Depends(current_active_user)]

current_active_superuser = fastapi_users.current_user(
    active=True, verified=True, superuser=True
)

AdminDep = Depends(current_active_superuser)
