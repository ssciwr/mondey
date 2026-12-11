from __future__ import annotations

import time
from collections import defaultdict
from collections.abc import AsyncIterator
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sqlalchemy import exists
from sqlalchemy import or_
from sqlalchemy import select as sqlalchemy_select
from sqlalchemy import union
from sqlalchemy import update
from sqlmodel import col
from sqlmodel import func
from sqlmodel import select
from starlette.concurrency import run_in_threadpool

from mondey_backend.dependencies import SessionDep
from mondey_backend.dependencies import UserAsyncSessionDep
from mondey_backend.logging import logger
from mondey_backend.models.children import Child
from mondey_backend.models.children import IndependentChildLink
from mondey_backend.models.milestones import MILESTONE_ANSWER_MAX
from mondey_backend.models.milestones import MILESTONE_ANSWER_MIN
from mondey_backend.models.milestones import ChildAnswerAnalysisFlag
from mondey_backend.models.milestones import Milestone
from mondey_backend.models.milestones import MilestoneAgeScore
from mondey_backend.models.milestones import MilestoneAgeScoreCollection
from mondey_backend.models.milestones import MilestoneAnswer
from mondey_backend.models.milestones import MilestoneAnswerAnalysis
from mondey_backend.models.milestones import MilestoneAnswerSession
from mondey_backend.models.milestones import MilestoneAnswerSessionAnalysis
from mondey_backend.models.milestones import MilestoneGroup
from mondey_backend.models.milestones import MilestoneGroupAgeScore
from mondey_backend.models.milestones import MilestoneGroupAgeScoreCollection
from mondey_backend.models.milestones import StatisticsUpdateResult
from mondey_backend.models.milestones import SuspiciousState
from mondey_backend.models.questions import ChildAnswer
from mondey_backend.models.questions import ChildQuestion
from mondey_backend.models.questions import UserAnswer
from mondey_backend.models.questions import UserQuestion
from mondey_backend.models.users import User
from mondey_backend.routers.utils import MilestoneAgeCurve
from mondey_backend.routers.utils import fit_milestone_age_curve
from mondey_backend.routers.utils import get_answer_session_child_ages_in_months
from mondey_backend.routers.utils import get_child_age_in_months
from mondey_backend.routers.utils import get_milestone_curves
from mondey_backend.routers.utils import (
    iter_sessions_with_previously_achieved_milestone_ids,
)
from mondey_backend.settings import app_settings
from mondey_backend.users import TEST_ACCOUNT_EMAIL_SUFFIX


async def get_test_account_user_ids(user_session: UserAsyncSessionDep) -> list[int]:
    """
    Lists user IDs that are identified as test accounts
    """
    res = await user_session.execute(
        select(User.id).where(col(User.email).like(f"%{TEST_ACCOUNT_EMAIL_SUFFIX}"))
    )
    return list(res.scalars().all())


def answer_sessions_with_valid_answers(
    answer_sessions: Sequence[MilestoneAnswerSession],
) -> list[MilestoneAnswerSession]:
    """Exclude corrupt sessions before they can break or contaminate aggregates."""
    valid_answer_sessions = []
    for answer_session in answer_sessions:
        invalid_milestone_ids = [
            answer.milestone_id
            for answer in answer_session.answers.values()
            if not MILESTONE_ANSWER_MIN <= answer.answer <= MILESTONE_ANSWER_MAX
        ]
        if invalid_milestone_ids:
            logger.error(
                "Excluding answer session %s with out-of-range answers for milestones %s",
                answer_session.id,
                invalid_milestone_ids,
            )
            continue
        valid_answer_sessions.append(answer_session)
    return valid_answer_sessions


def analyse_answer_session(
    session: SessionDep,
    milestone_answer_session: MilestoneAnswerSession,
    include_child_answer_flags: bool = False,
    include_display_metadata: bool = False,
    milestone_curves: dict[int, MilestoneAgeCurve | None] | None = None,
) -> MilestoneAnswerSessionAnalysis:
    """
    Compare the answers in a session against the answers expected for the child's age.

    The expected answer for a milestone is taken from its fitted age curve, which is
    defined at every age. Where a milestone has no usable curve we fall back to the mean
    answer observed at exactly this age, and if no child of this age has answered this
    milestone there is no expectation to compare against, so it is left out: counting it
    as an expected answer of 0 would make any child who has achieved the milestone look
    suspicious purely because they are the first of their age to be asked about it.

    :param session: the database session
    :param milestone_answer_session: the answer session to analyse
    :param include_child_answer_flags: whether to include the child answer flags
    :param include_display_metadata: whether to include the milestone display metadata
    :param milestone_curves: the milestone age curves, loaded if not supplied
    :return: the analysis, including the rms difference from the expected answers
    """
    analysis = MilestoneAnswerSessionAnalysis(
        rms=0, child_age=0, answers=[], child_answer_flags=[]
    )
    child = session.get(Child, milestone_answer_session.child_id)
    if child is None:
        logger.error(f"Child {milestone_answer_session.child_id} does not exist")
        return analysis
    if include_child_answer_flags:
        affirmative_child_answers = session.exec(
            select(ChildAnswer)
            .where(col(ChildAnswer.child_id) == milestone_answer_session.child_id)
            .where(col(ChildAnswer.answer) == "Ja")
            .order_by(col(ChildAnswer.question_id))
        ).all()
        for child_answer in affirmative_child_answers:
            question = child_answer.question
            analysis.child_answer_flags.append(
                ChildAnswerAnalysisFlag(
                    question_id=child_answer.question_id,
                    question={
                        lang_id: question_text.question
                        for lang_id, question_text in question.text.items()
                    },
                    answer=child_answer.answer,
                    additional_answer=child_answer.additional_answer,
                )
            )

    child_age = get_child_age_in_months(child, milestone_answer_session.created_at)
    if child_age > app_settings.MAX_CHILD_AGE_MONTHS:
        logger.warning(
            f"Child {child.id} has age {child_age} which is older than {app_settings.MAX_CHILD_AGE_MONTHS} months, skipping analysis"
        )
        return analysis
    if milestone_curves is None:
        milestone_curves = get_milestone_curves(session)
    analysis.child_age = child_age
    logger.debug(
        f"  - checking answer session {milestone_answer_session.id}, child age {child_age}"
    )
    diff = 0
    count = 0
    for milestone_id, answer in milestone_answer_session.answers.items():
        if answer.answer < 0:
            logger.debug(
                f"    - no answer available for milestone {milestone_id} - skipping"
            )
            continue
        score = session.get(
            MilestoneAgeScore, {"age": child_age, "milestone_id": milestone_id}
        )
        curve = milestone_curves.get(milestone_id)
        if curve is not None:
            expected_answer = float(curve.mean_answer(child_age))
        elif score is not None and score.count > 0:
            expected_answer = score.mean
        else:
            logger.debug(
                f"    - no expected answer available for milestone {milestone_id} - skipping"
            )
            continue
        if include_display_metadata:
            milestone = session.get(Milestone, milestone_id)
            if milestone is None:
                logger.warning(
                    f"    - milestone {milestone_id} or its group does not exist - skipping"
                )
                continue
            milestone_group = milestone.group
            if milestone_group is None or milestone_group.id is None:
                logger.warning(
                    f"    - milestone {milestone_id} or its group does not exist - skipping"
                )
                continue
            analysis.answers.append(
                MilestoneAnswerAnalysis(
                    milestone_id=milestone_id,
                    milestone_title={
                        lang_id: milestone_text.title
                        for lang_id, milestone_text in milestone.text.items()
                    },
                    milestone_order=milestone.order,
                    milestone_group_id=milestone_group.id,
                    milestone_group_name={
                        lang_id: group_text.title
                        for lang_id, group_text in milestone_group.text.items()
                    },
                    milestone_group_order=milestone_group.order,
                    answer=answer.answer,
                    avg_answer=expected_answer,
                    stddev_answer=score.stddev if score is not None else 0.0,
                )
            )
        diff += np.power(expected_answer - answer.answer, 2)
        count += 1
    if count == 0:
        analysis.rms = 0
    else:
        analysis.rms = np.sqrt(diff / count)
    logger.debug(f"    rms {analysis.rms}")
    return analysis


def flag_incomplete_answer_sessions(session: SessionDep):
    """
    Check for any answer sessions that are marked `completed` but have `-1` as an answer for any milestone,
    and set `complete` to `False` for those sessions.
    """
    answer_session_ids = set(
        session.exec(
            select(MilestoneAnswer.answer_session_id).where(
                col(MilestoneAnswer.answer) < 0
            )
        ).all()
    )
    for milestone_answer_session in session.exec(
        select(MilestoneAnswerSession)
        .where(col(MilestoneAnswerSession.completed))
        .where(col(MilestoneAnswerSession.id).in_(answer_session_ids))
    ).all():
        logger.warning(
            f"Answer session {milestone_answer_session.id} was marked completed but has missing answers, marking as incomplete"
        )
        milestone_answer_session.completed = False
        milestone_answer_session.expired = True
    session.commit()


def completed_non_test_answer_sessions(query, test_user_ids: list[int]):
    """Restrict a query of answer sessions to completed ones without test data.

    A session is excluded if a test account owns its child, started it, or saved
    any of its ratings: observers share a child's sessions.
    """
    test_rating = exists().where(
        col(MilestoneAnswer.answer_session_id) == col(MilestoneAnswerSession.id),
        col(MilestoneAnswer.user_id).in_(test_user_ids),
    )
    return query.join(
        Child, col(MilestoneAnswerSession.child_id) == col(Child.id)
    ).where(
        col(MilestoneAnswerSession.completed),
        col(Child.user_id).not_in(test_user_ids),
        col(MilestoneAnswerSession.user_id).not_in(test_user_ids),
        ~test_rating,
    )


def flag_suspicious_answer_sessions(
    session: SessionDep,
    test_account_user_ids_to_exclude: list[int],
    threshold: float = 1.0,
):
    """
    Flag any new answer sessions with rms difference to average answers for that age greater than `threshold` as suspicious.
    Only updates sessions that with unknown SuspiciousState (i.e. that haven't been analysed or manually tagged by an admin).
    The answers are compared against the milestone age curves fitted by the previous
    statistics update, since which sessions are suspicious determines which of them the
    curves in this update are fitted from.
    """
    milestone_curves = get_milestone_curves(session)
    milestone_answer_sessions = session.exec(
        completed_non_test_answer_sessions(
            select(MilestoneAnswerSession), test_account_user_ids_to_exclude
        ).where(col(MilestoneAnswerSession.suspicious_state) == SuspiciousState.unknown)
    ).all()
    logger.debug(
        f"  - found {len(milestone_answer_sessions)} answer sessions to check for suspiciousness"
    )
    for milestone_answer_session in milestone_answer_sessions:
        try:
            analysis = analyse_answer_session(
                session, milestone_answer_session, milestone_curves=milestone_curves
            )
            state = (
                SuspiciousState.suspicious
                if analysis.rms > threshold
                else SuspiciousState.not_suspicious
            )
            logger.debug(
                f"Marking answer session {milestone_answer_session.id} with rms difference {analysis.rms} as {'not' if state == SuspiciousState.not_suspicious else ''} suspicious"
            )
            milestone_answer_session.suspicious_state = state
        except AttributeError as e:
            logger.exception(e)


async def async_update_stats(
    session: SessionDep,
    user_session: UserAsyncSessionDep,
) -> StatisticsUpdateResult:
    """Update the recorded statistics of the milestonegroups and milestones.
    It only uses completed milestoneanswersesssions, excluding those from test users or those that are marked as suspicious.
    Args:
        session (SessionDep): database session
        user_session (UserAsyncSessionDep): user session

    Returns:
        StatisticsUpdateResult: number of answer sessions and answers used, and the runtime in seconds.
    """
    start_time = time.monotonic()
    logger.info("Starting statistics update")

    logger.info("  - flagging incomplete answer sessions")
    flag_incomplete_answer_sessions(session)

    # We gather these first then exclude later so that we don't do a FK join on the user_id<->email for stale+filtering
    test_account_user_ids_to_exclude = await get_test_account_user_ids(user_session)

    logger.info("  - flagging suspicious answer sessions")
    flag_suspicious_answer_sessions(session, test_account_user_ids_to_exclude)

    for answer_session in session.exec(select(MilestoneAnswerSession)).all():
        answer_session.included_in_statistics = False

    logger.info("  - collecting answer sessions")
    # get MilestoneAnswerSessions to be used for calculating statistics
    # filter to keep only those that are not test accounts and are explicitly marked as not suspicious (either by system or admin)
    answer_session_filter = completed_non_test_answer_sessions(
        select(MilestoneAnswerSession), test_account_user_ids_to_exclude
    ).where(
        (col(MilestoneAnswerSession.suspicious_state) == SuspiciousState.not_suspicious)
        | (
            col(MilestoneAnswerSession.suspicious_state)
            == SuspiciousState.admin_not_suspicious
        )
    )

    milestone_answer_sessions = answer_sessions_with_valid_answers(
        session.exec(answer_session_filter).all()
    )

    child_ages = get_answer_session_child_ages_in_months(
        session, milestone_answer_sessions
    )
    logger.info(
        f"  - calculating statistics using {len(milestone_answer_sessions)} answer sessions"
    )
    # array of values to store answer counts for each milestone and child age:
    max_milestone_id = session.exec(select(func.max(col(Milestone.id)))).one_or_none()
    if max_milestone_id is None:
        logger.info("No milestones found, skipping statistics update")
        return StatisticsUpdateResult(
            answer_sessions=0,
            answers=0,
            runtime_seconds=time.monotonic() - start_time,
        )
    m_counts = np.zeros(
        (max_milestone_id + 1, app_settings.MAX_CHILD_AGE_MONTHS + 1, 4),
        dtype=np.uint64,
    )
    # arrays of values to store counts, sum of scores and sum of scores squared for each milestone group & age:
    max_milestone_group_id = session.exec(
        select(func.max(col(MilestoneGroup.id)))
    ).one_or_none()
    if max_milestone_group_id is None:
        logger.info("No milestone groups found, skipping statistics update")
        return StatisticsUpdateResult(
            answer_sessions=0,
            answers=0,
            runtime_seconds=time.monotonic() - start_time,
        )
    mg_shape = (max_milestone_group_id + 1, app_settings.MAX_CHILD_AGE_MONTHS + 1)
    mg_counts = np.zeros(mg_shape, dtype=np.uint64)
    mg_sum_scores = np.zeros(mg_shape, dtype=np.float64)
    mg_sum_squaredscores = np.zeros(mg_shape, dtype=np.float64)

    milestones = session.exec(select(Milestone)).all()
    milestone_group_ids = session.exec(select(MilestoneGroup.id)).all()

    num_answer_sessions = 0
    num_answers = 0

    # First pass: count the answers for each milestone and child age. Only answers that
    # were actually given are counted, so these counts are not affected by imputation.
    logger.info("  - collecting milestone answers")
    for milestone_answer_session in milestone_answer_sessions:
        child_age = child_ages[milestone_answer_session.id]  # type: ignore
        if 0 <= child_age <= app_settings.MAX_CHILD_AGE_MONTHS:
            for milestone in milestones:
                answer = milestone_answer_session.answers.get(milestone.id)  # type: ignore
                if answer is not None:
                    m_counts[milestone.id][child_age][answer.answer] += 1

    # Fit an age curve to each milestone from those counts. The curve gives the mean
    # answer as a function of child age, which is what we impute below for a milestone
    # that an answer session does not contain.
    logger.info("  - fitting milestone age curves")
    milestone_curves = {
        milestone.id: fit_milestone_age_curve(m_counts[milestone.id])  # type: ignore
        for milestone in milestones
    }
    # A milestone whose curve could not be fitted (typically one that is too new to have
    # many answers) is left out of its group's average entirely, for every answer session,
    # rather than having a value imputed for it. Imputing from a curve fitted to a handful
    # of answers would just be interpolating noise, and imputing a fixed value would bias
    # the group statistics, since no existing answer session contains the new milestone.
    # Leaving it out for every session keeps the group averages comparable between children.
    milestones_in_group_statistics = [
        milestone
        for milestone in milestones
        if milestone_curves[milestone.id].fit_ok  # type: ignore
    ]
    for milestone in milestones:
        if not milestone_curves[milestone.id].fit_ok:  # type: ignore
            logger.info(
                f"    - milestone {milestone.id} has no usable age curve "
                f"({milestone_curves[milestone.id].n_answers} answers), "  # type: ignore
                f"excluding it from milestone group statistics"
            )

    # Second pass: average over the milestones in each group to get a score per answer
    # session, inferring a value for any milestone without an answer.
    logger.info("  - calculating milestone group statistics")
    for (
        milestone_answer_session,
        achieved_milestone_ids,
    ) in iter_sessions_with_previously_achieved_milestone_ids(
        session, milestone_answer_sessions
    ):
        child_age = child_ages[milestone_answer_session.id]  # type: ignore
        if 0 <= child_age <= app_settings.MAX_CHILD_AGE_MONTHS:
            logger.debug(
                f"    - answer session={milestone_answer_session.id} child_age={child_age}"
            )
            mg_local_count = np.zeros(max_milestone_group_id + 1)
            mg_local_sum = np.zeros(max_milestone_group_id + 1)
            for milestone in milestones_in_group_statistics:
                answer = milestone_answer_session.answers.get(milestone.id)  # type: ignore
                if answer is not None:
                    answer_value = float(answer.answer)
                elif milestone.id in achieved_milestone_ids:
                    # the child achieved this milestone in an earlier session, which is why
                    # it is not in this one - we know the answer, so we do not impute it
                    answer_value = 3.0
                else:
                    # the child was not asked about this milestone, because they are too
                    # young for it or it did not exist yet, so a missing answer is
                    # informative: the fitted curve gives the mean answer of children of
                    # this age for this milestone.
                    answer_value = float(
                        milestone_curves[milestone.id].mean_answer(child_age)  # type: ignore
                    )
                    logger.debug(
                        f"    - milestone_group_id={milestone.group_id} milestone_id={milestone.id} imputed_answer={answer_value}"
                    )
                mg_local_count[milestone.group_id] += 1
                mg_local_sum[milestone.group_id] += answer_value
            for milestone_group_id in milestone_group_ids:
                # skip groups with no milestone that has a usable age curve: there is no
                # score to record and dividing by a zero count would produce nan
                if mg_local_count[milestone_group_id] == 0:
                    continue
                mg_avg_score = (
                    mg_local_sum[milestone_group_id]
                    / mg_local_count[milestone_group_id]
                )
                logger.debug(
                    f"    - milestone group {milestone_group_id}: avg score {mg_avg_score}"
                )
                mg_counts[milestone_group_id][child_age] += 1
                mg_sum_scores[milestone_group_id][child_age] += mg_avg_score
                mg_sum_squaredscores[milestone_group_id][child_age] += np.pow(
                    mg_avg_score, 2
                )
            milestone_answer_session.included_in_statistics = True
            num_answer_sessions += 1
            num_answers += len(milestone_answer_session.answers)

    # save statistics
    logger.info("  - saving milestone statistics")
    for milestone in milestones:
        save_milestone_statistics(
            session,
            milestone.id,  # type: ignore
            m_counts[milestone.id],  # type: ignore
            milestone_curves[milestone.id],  # type: ignore
        )
    logger.info("  - saving milestone group statistics")
    for milestone_group_id in session.exec(select(MilestoneGroup.id)).all():
        save_milestone_group_statistics(
            session,
            milestone_group_id,  # type: ignore
            mg_counts[milestone_group_id],
            mg_sum_scores[milestone_group_id],
            mg_sum_squaredscores[milestone_group_id],
        )

    session.commit()
    logger.info("  - done")
    return StatisticsUpdateResult(
        answer_sessions=num_answer_sessions,
        answers=num_answers,
        runtime_seconds=time.monotonic() - start_time,
    )


def save_milestone_statistics(
    session: SessionDep,
    milestone_id: int,
    counts: np.ndarray,
    curve: MilestoneAgeCurve,
) -> None:
    """
    Construct a MilestoneAgeScoreCollection of MilestoneAgeScores for a milestone using the supplied statistics.

    Parameters
    ----------
    session: SessionDep
        the database session
    milestone_id : int
        id of the milestone to calculate the statistics for
    counts: np.ndarray
        the counts of each answer per age in months, where the index corresponds to the age in months, then the answer
    curve: MilestoneAgeCurve
        the age curve fitted to `counts` for this milestone
    """
    collection = session.get(MilestoneAgeScoreCollection, milestone_id)
    if collection is None:
        collection = MilestoneAgeScoreCollection(milestone_id=milestone_id)
        session.add(collection)

    # only the fit is stored: the expected age and the relevant age range are derived
    # from it whenever they are asked for, see milestone_age_score_collection_public
    collection.curve_midpoint = curve.midpoint if curve.fit_ok else 0.0
    collection.curve_steepness = curve.steepness if curve.fit_ok else 0.0
    collection.curve_fit_ok = curve.fit_ok
    collection.curve_n_answers = curve.n_answers

    # ensure that we have a MilestoneAgeScore for this milestone for each child age up to the maximum child age
    if (
        session.get(
            MilestoneAgeScore,
            ({"milestone_id": milestone_id, "age": app_settings.MAX_CHILD_AGE_MONTHS}),
        )
        is None
    ):
        for age in range(0, app_settings.MAX_CHILD_AGE_MONTHS + 1):
            score = session.get(
                MilestoneAgeScore, ({"milestone_id": milestone_id, "age": age})
            )
            if score is None:
                score = MilestoneAgeScore(
                    age=age,
                    milestone_id=milestone_id,
                    c0=0,
                    c1=0,
                    c2=0,
                    c3=0,
                )
                session.add(score)
    # do a bulk update of the MilestoneAgeScores for this milestone
    session.execute(
        update(MilestoneAgeScore),
        [
            {
                "age": age,
                "milestone_id": milestone_id,
                "c0": int(counts[age][0]),
                "c1": int(counts[age][1]),
                "c2": int(counts[age][2]),
                "c3": int(counts[age][3]),
            }
            for age in range(0, app_settings.MAX_CHILD_AGE_MONTHS + 1)
        ],
    )


def save_milestone_group_statistics(
    session: SessionDep,
    milestone_group_id: int,
    count: np.ndarray,
    sum_scores: np.ndarray,
    sum_squaredscores: np.ndarray,
) -> None:
    """
    Construct a MilestoneGroupAgeScoreCollection of MilestoneGroupAgeScores for a milestone using the supplied statistics.

    Parameters
    ----------
    session: SessionDep
        the database session
    milestone_group_id : int
        id of the milestone group to calculate the statistics for
    count: np.ndarray
        the count of answers per age in months, where the index corresponds to the age in months
    sum_scores: np.ndarray
        the sum of scores per age in months, where the index corresponds to the age in months
    sum_squaredscores: np.ndarray
        the sum of scores squared per age in months, where the index corresponds to the age in months
    """

    collection = session.get(MilestoneGroupAgeScoreCollection, milestone_group_id)

    if collection is None:
        collection = MilestoneGroupAgeScoreCollection(
            milestone_group_id=milestone_group_id
        )
        session.add(collection)

    # ensure that we have a MilestoneGroupAgeScore for this milestone for each child age up to the maximum child age
    if (
        session.get(
            MilestoneGroupAgeScore,
            (
                {
                    "milestone_group_id": milestone_group_id,
                    "age": app_settings.MAX_CHILD_AGE_MONTHS,
                }
            ),
        )
        is None
    ):
        for age in range(0, app_settings.MAX_CHILD_AGE_MONTHS + 1):
            score = session.get(
                MilestoneGroupAgeScore,
                ({"milestone_group_id": milestone_group_id, "age": age}),
            )
            if score is None:
                score = MilestoneGroupAgeScore(
                    age=age,
                    milestone_group_id=milestone_group_id,
                    count=0,
                    sum_score=0.0,
                    sum_squaredscore=0.0,
                )
                session.add(score)

    # do a bulk update of the MilestoneGroupAgeScores for this milestone group
    session.execute(
        update(MilestoneGroupAgeScore),
        [
            {
                "age": age,
                "milestone_group_id": milestone_group_id,
                "count": int(count[age]),
                "sum_score": sum_scores[age],
                "sum_squaredscore": sum_squaredscores[age],
            }
            for age in range(0, app_settings.MAX_CHILD_AGE_MONTHS + 1)
        ],
    )


async def get_user_ids(
    user_session: UserAsyncSessionDep, research_group_id: int
) -> list[int]:
    users = await user_session.execute(
        select(User).where(col(User.research_group_id) == research_group_id)
    )
    return [user.id for user in users.scalars().all()]


async def get_user_research_group_ids(
    user_session: UserAsyncSessionDep, user_ids: set[int]
) -> dict[int, int]:
    if not user_ids:
        return {}
    users = await user_session.execute(select(User).where(col(User.id).in_(user_ids)))
    return {user.id: user.research_group_id for user in users.scalars().all()}


def make_datatable(
    milestone_answer_sessions: Sequence[MilestoneAnswerSession],
    milestone_answers: pd.DataFrame,
    user_answers: pd.DataFrame,
    child_answers: pd.DataFrame,
    child_ages: dict[int, int],
    user_research_group_ids: dict[int, int],
    child_owners: dict[int, int],
) -> pd.DataFrame:
    datatable: list[dict[str, str | int | float]] = []
    for milestone_answer_session in milestone_answer_sessions:
        child_age = child_ages.get(milestone_answer_session.id)  # type: ignore
        if child_age is not None:
            child_id = milestone_answer_session.child_id
            owner_id = child_owners[child_id]
            row = {
                "child_age": child_age,
                "answer_session_id": milestone_answer_session.id,
                "research_group_id": user_research_group_ids.get(owner_id, 0),
                "user_id": owner_id,
                "child_id": child_id,
            }
            datatable.append(row)  # type: ignore
    df = pd.DataFrame(datatable)
    if "answer_session_id" in df.columns:
        df.set_index("answer_session_id", inplace=True)
    df = df.merge(milestone_answers, how="left", left_index=True, right_index=True)
    if "user_id" in df.columns:
        df = df.merge(user_answers, how="left", left_on="user_id", right_index=True)
        df.drop(columns=["user_id"], inplace=True)
    if "child_id" in df.columns:
        df = df.merge(child_answers, how="left", left_on="child_id", right_index=True)
    return df


def get_milestone_answers(session: SessionDep) -> pd.DataFrame:
    milestone_ids = session.exec(select(Milestone.id).order_by(col(Milestone.id))).all()
    milestone_answers: dict[int, dict[str, int]] = defaultdict(dict)
    # only the answers in observation rounds, not those from continuous observation
    for answer in session.exec(
        select(MilestoneAnswer).where(
            col(MilestoneAnswer.answer_session_id).is_not(None)
        )
    ).all():
        milestone_answers[answer.answer_session_id][  # type: ignore
            f"milestone_id_{answer.milestone_id}"
        ] = answer.answer
    df = pd.DataFrame.from_dict(
        milestone_answers,
        orient="index",
        columns=[f"milestone_id_{milestone_id}" for milestone_id in milestone_ids],
    )
    return df


def get_answers(
    session: SessionDep,
    answer_type_name: str,
    *,
    user_ids: set[int] | None = None,
) -> pd.DataFrame:
    if answer_type_name == "user":
        question_type = UserQuestion
        answer_type = UserAnswer
    elif answer_type_name == "child":
        question_type = ChildQuestion  # type: ignore
        answer_type = ChildAnswer  # type: ignore
    else:
        raise ValueError(
            f"Invalid answer_type_name '{answer_type_name}': must be 'user' or 'child'"
        )
    question_additional_options = {
        q.id: q.additional_option
        for q in session.exec(
            select(question_type).order_by(col(question_type.id))
        ).all()
    }
    answers: dict[int, dict[str, str | int | float]] = defaultdict(dict)
    query = select(answer_type)
    if user_ids is not None:
        query = query.where(col(UserAnswer.user_id).in_(user_ids))
    for answer in session.exec(query).all():
        answer_value = answer.answer
        # if the selected answer is the additional option, use the additional answer instead
        if (
            answer_value == question_additional_options.get(answer.question_id)
            and answer.additional_answer
        ):
            answer_value = answer.additional_answer
        answers[getattr(answer, f"{answer_type_name}_id")][
            f"{answer_type_name}_question_{answer.question_id}"
        ] = answer_value
    df = pd.DataFrame.from_dict(
        answers,
        orient="index",
        columns=[
            f"{answer_type_name}_question_{question_id}"
            for question_id in question_additional_options
        ],
    )
    return df


async def research_user_filters(
    user_session: UserAsyncSessionDep, research_group_id: int | None
) -> tuple[list[int], list[int] | None]:
    """The test accounts to exclude from research data, and the research group's
    accounts to restrict it to (None for all)."""
    test_user_ids = await get_test_account_user_ids(user_session)
    group_user_ids = (
        await get_user_ids(user_session, research_group_id)
        if research_group_id is not None
        else None
    )
    return test_user_ids, group_user_ids


def research_answer_sessions(
    query, test_user_ids: list[int], group_user_ids: list[int] | None
):
    """Restrict a query of answer sessions to those exported for research.

    These are completed sessions of non-test children (of the research group's
    children, if given) that an admin hasn't flagged as suspicious, and without
    out-of-range answers (see `answer_sessions_with_valid_answers`).
    """
    out_of_range_answer = exists().where(
        col(MilestoneAnswer.answer_session_id) == col(MilestoneAnswerSession.id),
        or_(
            col(MilestoneAnswer.answer) < MILESTONE_ANSWER_MIN,
            col(MilestoneAnswer.answer) > MILESTONE_ANSWER_MAX,
        ),
    )
    query = completed_non_test_answer_sessions(query, test_user_ids).where(
        col(MilestoneAnswerSession.suspicious_state)
        != SuspiciousState.admin_suspicious,
        ~out_of_range_answer,
    )
    if group_user_ids is not None:
        query = query.where(col(Child.user_id).in_(group_user_ids))
    return query


def collect_research_answer_sessions(
    session: SessionDep, test_user_ids: list[int], group_user_ids: list[int] | None
) -> tuple[list[MilestoneAnswerSession], dict[int, int]]:
    """The answer sessions exported for research, and the owner of each child."""
    rows = session.exec(
        research_answer_sessions(
            select(MilestoneAnswerSession, Child.user_id), test_user_ids, group_user_ids
        )
    ).all()
    return [answer_session for answer_session, _ in rows], {
        answer_session.child_id: owner_id for answer_session, owner_id in rows
    }


def make_research_observer_tables(
    session: SessionDep,
    test_user_ids: list[int],
    group_user_ids: list[int] | None,
) -> dict[str, pd.DataFrame]:
    """The supplementary research tables about who observed which children."""
    eligible = research_answer_sessions(
        select(
            MilestoneAnswerSession.id,
            MilestoneAnswerSession.child_id,
            MilestoneAnswerSession.user_id,
        ),
        test_user_ids,
        group_user_ids,
    ).subquery()
    eligible_child_ids = select(eligible.c.child_id)
    links = session.exec(
        select(IndependentChildLink.child_id_a, IndependentChildLink.child_id_b)
        .where(
            col(IndependentChildLink.child_id_a).in_(eligible_child_ids),
            col(IndependentChildLink.child_id_b).in_(eligible_child_ids),
        )
        .order_by(
            col(IndependentChildLink.child_id_a),
            col(IndependentChildLink.child_id_b),
        )
    ).all()
    # The observers of each round are the user who started it and the users who
    # saved its ratings, including ratings carried over from an earlier round.
    # Unlike access to the child, this doesn't change when someone leaves it.
    starters = sqlalchemy_select(eligible.c.child_id, eligible.c.id, eligible.c.user_id)
    raters = sqlalchemy_select(
        eligible.c.child_id, eligible.c.id, col(MilestoneAnswer.user_id)
    ).join(MilestoneAnswer, col(MilestoneAnswer.answer_session_id) == eligible.c.id)
    round_observers = sorted(
        (child_id, answer_session_id, user_id)
        for child_id, answer_session_id, user_id in session.execute(
            union(starters, raters)
        )
        if user_id is not None
    )
    continuous_answers = continuous_research_answers(
        session, test_user_ids, group_user_ids
    )
    # only the questionnaires of the research group's accounts are exported
    observer_ids = {user_id for _, _, user_id in round_observers}
    observer_ids.update(continuous_answers["observer_id"].tolist())
    if group_user_ids is not None:
        observer_ids.intersection_update(group_user_ids)
    observer_answers = get_answers(session, "user", user_ids=observer_ids).reindex(
        sorted(observer_ids)
    )
    observer_answers.insert(0, "observer_id", observer_answers.index)
    return {
        "answer_session_observers": pd.DataFrame(
            round_observers, columns=["child_id", "answer_session_id", "observer_id"]
        ),
        "observer_answers": observer_answers,
        "independent_child_links": pd.DataFrame(
            links, columns=["child_id_a", "child_id_b"]
        ),
        "continuous_milestone_answers": continuous_answers,
    }


def continuous_research_answers(
    session: SessionDep,
    test_user_ids: list[int],
    group_user_ids: list[int] | None,
) -> pd.DataFrame:
    """Every answer given in continuous observation, outside of an observation round.

    These are not used in the statistics. Answers of test accounts and of children that
    test accounts own are excluded, as are children outside the research group, if given.
    """
    query = (
        select(MilestoneAnswer, Child)
        .join(Child, col(MilestoneAnswer.child_id) == col(Child.id))
        .where(
            col(MilestoneAnswer.answer_session_id).is_(None),
            col(MilestoneAnswer.user_id).not_in(test_user_ids),
            col(Child.user_id).not_in(test_user_ids),
        )
        .order_by(col(MilestoneAnswer.id))
    )
    if group_user_ids is not None:
        query = query.where(col(Child.user_id).in_(group_user_ids))
    columns = [
        "child_id",
        "milestone_id",
        "answer",
        "answered_at",
        "child_age",
        "observer_id",
    ]
    rows = [
        (
            answer.child_id,
            answer.milestone_id,
            answer.answer,
            answer.answered_at.isoformat() if answer.answered_at else None,
            get_child_age_in_months(child, answer.answered_at.date())
            if answer.answered_at
            else None,
            answer.user_id,
        )
        for answer, child in session.exec(query)
    ]
    return pd.DataFrame(rows, columns=columns)


@dataclass
class ResearchExport:
    data: pd.DataFrame
    observer_tables: dict[str, pd.DataFrame]


async def iter_research_data(
    session: SessionDep,
    user_session: UserAsyncSessionDep,
    research_group_id: int | None = None,
) -> AsyncIterator[str | ResearchExport]:
    """Yield the name of each stage before starting it, then the finished tables.

    Synchronous database and dataframe work runs sequentially in the thread pool,
    leaving the event loop free to deliver progress and serve other requests.
    """
    logger.info("Extracting research data...")
    yield "checkingAccess"
    test_user_ids_to_exclude, group_user_ids = await research_user_filters(
        user_session, research_group_id
    )
    logger.info(
        f"  - collected {len(test_user_ids_to_exclude)} test user ids to exclude"
    )
    yield "answerSessions"
    milestone_answer_sessions, child_owners = await run_in_threadpool(
        collect_research_answer_sessions,
        session,
        test_user_ids_to_exclude,
        group_user_ids,
    )
    logger.info(
        f"  - collected {len(milestone_answer_sessions)} milestone answer sessions"
    )
    yield "milestoneAnswers"
    milestone_answers = await run_in_threadpool(get_milestone_answers, session)
    logger.info(f"  - collected {len(milestone_answers)} milestone answers")
    yield "childAges"
    child_ages = await run_in_threadpool(
        get_answer_session_child_ages_in_months, session, milestone_answer_sessions
    )
    logger.info(f"  - collected {len(child_ages)} child ages")
    yield "userAnswers"
    user_answers = await run_in_threadpool(get_answers, session, "user")
    logger.info(f"  - collected {len(user_answers)} user answers")
    yield "childAnswers"
    child_answers = await run_in_threadpool(get_answers, session, "child")
    logger.info(f"  - collected {len(child_answers)} child answers")
    yield "researchGroups"
    user_research_group_ids = await get_user_research_group_ids(
        user_session,
        set(child_owners.values()),
    )
    logger.info(f"  - collected {len(user_research_group_ids)} researcher codes")
    yield "observerTables"
    observer_tables = await run_in_threadpool(
        make_research_observer_tables,
        session,
        test_user_ids_to_exclude,
        group_user_ids,
    )
    logger.info("  - collected the observer tables")
    yield "assembling"
    datatable = await run_in_threadpool(
        make_datatable,
        milestone_answer_sessions,
        milestone_answers,
        user_answers,
        child_answers,
        child_ages,
        user_research_group_ids,
        child_owners,
    )
    # The generator stays suspended while the caller sends the table, so release these first.
    del (
        milestone_answer_sessions,
        milestone_answers,
        child_ages,
        user_answers,
        child_answers,
        user_research_group_ids,
        child_owners,
    )
    logger.info("...done")
    yield ResearchExport(datatable, observer_tables)
