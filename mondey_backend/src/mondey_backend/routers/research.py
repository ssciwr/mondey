from __future__ import annotations

import json

import pandas as pd
from fastapi import APIRouter
from fastapi.responses import Response
from fastapi.responses import StreamingResponse
from sqlmodel import select
from starlette.concurrency import run_in_threadpool

from ..dependencies import CurrentActiveResearchDep
from ..dependencies import ResearchDep
from ..dependencies import SessionDep
from ..dependencies import UserAsyncSessionDep
from ..logging import logger
from ..models.milestones import Milestone
from ..models.questions import ChildQuestion
from ..models.questions import UserQuestion
from ..models.users import User
from ..statistics import ResearchObserverTable
from ..statistics import get_test_account_user_ids
from ..statistics import get_user_ids
from ..statistics import iter_research_data
from ..statistics import make_research_observer_table


def research_group_filter(researcher: User) -> int | None:
    """The research group whose data the researcher may export, or None for all."""
    return None if researcher.full_data_access else researcher.research_group_id


def create_router() -> APIRouter:
    router = APIRouter(
        prefix="/research", tags=["research"], dependencies=[ResearchDep]
    )

    @router.get(
        "/data/",
        response_class=StreamingResponse,
        responses={200: {"content": {"application/jsonl": {}}}},
    )
    async def get_research_data(
        session: SessionDep,
        user_session: UserAsyncSessionDep,
        current_active_researcher: CurrentActiveResearchDep,
    ):
        """Return research records as a stream of JSON Lines.

        A progress record naming each stage precedes one data record containing
        the array of records. Errors after streaming starts produce an error
        record instead.
        """
        research_group_id_filter = research_group_filter(current_active_researcher)

        def progress(stage: str) -> str:
            return json.dumps({"type": "progress", "stage": stage}) + "\n"

        def to_json_bytes(df: pd.DataFrame) -> bytes:
            return df.to_json(orient="records").encode()

        async def events():
            try:
                async for update in iter_research_data(
                    session, user_session, research_group_id_filter
                ):
                    if isinstance(update, str):
                        yield progress(update)
                    else:
                        yield progress("transferring")
                        data = await run_in_threadpool(to_json_bytes, update)
                        # Sent whole so it is compressed as a single block.
                        yield b'{"type":"data","data":'
                        yield data
                        yield b"}\n"
            except Exception:
                logger.exception("Research data extraction failed")
                # HTTP headers have already been sent; report failure in-band.
                yield '{"type":"error"}\n'

        return StreamingResponse(
            events(),
            media_type="application/jsonl",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )

    @router.get(
        "/observer-data/{table}",
        response_class=Response,
        responses={
            200: {
                "content": {
                    "text/csv": {"schema": {"type": "string", "format": "binary"}}
                }
            }
        },
    )
    async def download_research_observer_data(
        session: SessionDep,
        user_session: UserAsyncSessionDep,
        current_active_researcher: CurrentActiveResearchDep,
        table: ResearchObserverTable,
    ) -> Response:
        group = research_group_filter(current_active_researcher)
        test_user_ids = await get_test_account_user_ids(user_session)
        group_user_ids = (
            await get_user_ids(user_session, group) if group is not None else None
        )

        def export_csv() -> str:
            data = make_research_observer_table(
                session, table, test_user_ids, group_user_ids, group
            )
            return data.to_csv(index=False)

        return Response(
            await run_in_threadpool(export_csv),
            media_type="text/csv",
            headers={
                "Cache-Control": "no-store",
                "Content-Disposition": f'attachment; filename="{table}.csv"',
            },
        )

    @router.get("/names/", response_model=dict[str, dict[int, str]])
    async def get_research_names(session: SessionDep, lang_id: str = "de"):
        milestones = session.exec(select(Milestone)).all()

        def milestone_label(milestone: Milestone) -> str:
            group_text = milestone.group.text.get(lang_id)
            milestone_text = milestone.text.get(lang_id)
            return " :: ".join(
                part
                for part in (
                    milestone.name,
                    group_text.title if group_text else "",
                    milestone_text.title if milestone_text else "",
                )
                if part
            )

        return {
            "milestone": {m.id: m.name for m in milestones},
            "milestone_label": {m.id: milestone_label(m) for m in milestones},
            "user_question": {
                q.id: q.name for q in session.exec(select(UserQuestion)).all()
            },
            "child_question": {
                q.id: q.name for q in session.exec(select(ChildQuestion)).all()
            },
        }

    return router
