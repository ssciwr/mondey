import datetime

import numpy as np
import pytest

from mondey_backend.models.milestones import MilestoneAnswer
from mondey_backend.models.milestones import MilestoneAnswerSession
from mondey_backend.models.milestones import MilestoneGroupAgeScore
from mondey_backend.models.milestones import MilestoneGroupAgeScoreCollection
from mondey_backend.routers.scores import TrafficLight
from mondey_backend.routers.scores import compute_feedback_milestone_group
from mondey_backend.routers.scores import compute_milestonegroup_feedback_detailed
from mondey_backend.routers.scores import compute_milestonegroup_feedback_summary
from mondey_backend.routers.utils import get_milestonegroups_for_answersession
from mondey_backend.statistics import async_update_stats


def test_get_milestonegroups_for_answersession(session):
    answersession = session.get(MilestoneAnswerSession, 1)
    milestonegroups = get_milestonegroups_for_answersession(session, answersession)
    assert len(milestonegroups) == 1
    assert milestonegroups[1].id == 1


def test_get_milestonegroups_for_answersession_no_data(session):
    milestonegroups = get_milestonegroups_for_answersession(
        session, MilestoneAnswerSession()
    )
    assert len(milestonegroups) == 0


@pytest.mark.parametrize("n", [10, 100, 1000, 99999])
def test_compute_feedback_milestone_group(n: int):
    avg_scores = np.random.random_sample(n) * 3  # random scores between 0 and 3
    dummy_scores = MilestoneGroupAgeScore(
        milestone_group_id=1,
        age=8,
        count=len(avg_scores),
        sum_score=np.sum(avg_scores),
        sum_squaredscore=np.sum(np.square(avg_scores)),
    )
    mean = np.mean(avg_scores)
    stddev = np.std(avg_scores, ddof=1)

    assert dummy_scores.mean == pytest.approx(mean)
    assert dummy_scores.stddev == pytest.approx(stddev)

    # green
    assert compute_feedback_milestone_group(dummy_scores, mean) == 1
    assert compute_feedback_milestone_group(dummy_scores, mean + stddev) == 1
    assert compute_feedback_milestone_group(dummy_scores, mean - 0.99 * stddev) == 1

    # yellow
    assert compute_feedback_milestone_group(dummy_scores, mean - 1.01 * stddev) == 0
    assert compute_feedback_milestone_group(dummy_scores, mean - 1.99 * stddev) == 0

    # red
    assert compute_feedback_milestone_group(dummy_scores, mean - 2.01 * stddev) == -1
    assert compute_feedback_milestone_group(dummy_scores, mean - 2.99 * stddev) == -1
    assert compute_feedback_milestone_group(dummy_scores, mean - 3.01 * stddev) == -1


@pytest.mark.parametrize("score", [1.5, 1.0, 2.0])
def test_compute_feedback_milestone_group_no_variation(score: float):
    # every session had the same score, e.g. because the only milestone in this group
    # with a fitted curve was imputed for all of them. There is no spread to compare
    # against, so there is no feedback to give - and no division by zero either.
    n = 20
    avg_score = 1.5
    dummy_scores = MilestoneGroupAgeScore(
        milestone_group_id=1,
        age=8,
        count=n,
        sum_score=n * avg_score,
        sum_squaredscore=n * avg_score * avg_score,
    )
    assert dummy_scores.stddev == 0.0
    assert compute_feedback_milestone_group(dummy_scores, score) == -2


def test_compute_feedback_milestone_group_no_stats():
    assert compute_feedback_milestone_group(None, 1.0) == -2


@pytest.mark.parametrize("n", [0, 1, 2, 3])
def test_compute_feedback_milestone_group_too_few_samples(n: int):
    dummy_scores = MilestoneGroupAgeScore(
        milestone_group_id=1,
        age=8,
        count=n,
        sum_score=1,
        sum_squaredscore=1,
    )
    assert compute_feedback_milestone_group(dummy_scores, 4) == -2
    assert compute_feedback_milestone_group(dummy_scores, 3) == -2
    assert compute_feedback_milestone_group(dummy_scores, 2) == -2
    assert compute_feedback_milestone_group(dummy_scores, 1) == -2
    assert compute_feedback_milestone_group(dummy_scores, 0) == -2


@pytest.mark.asyncio
async def test_compute_summary_milestonegroup_feedback_for_answersession_with_recompute(
    session, user_session
):
    child_age = 8
    existing_age_8_milestone_group1_scores = [np.mean([1, 0, 0])]  # existing statistics
    statistics = session.get(MilestoneGroupAgeScoreCollection, 1)
    assert statistics.scores[child_age].mean == pytest.approx(
        np.mean(existing_age_8_milestone_group1_scores)
    )
    assert (
        statistics.scores[child_age].stddev == 0
    )  # not enough samples to compute stddev
    # not enough stats to give feedback for answer session 1
    feedback = compute_milestonegroup_feedback_summary(
        session, session.get(MilestoneAnswerSession, 1)
    )
    assert feedback[1] == TrafficLight.invalid.value
    assert len(feedback) == 1
    # answer session 2
    feedback = compute_milestonegroup_feedback_summary(
        session, session.get(MilestoneAnswerSession, 2)
    )
    assert feedback[1] == TrafficLight.invalid.value
    assert len(feedback) == 1

    # update stats to include answer sessions 2 and 4.
    # The test answer sessions only contain a handful of answers, all at a single child
    # age, so no milestone age curve can be fitted and the milestone group statistics
    # are left empty (see test_calculate_milestonegroup_statistics).
    await async_update_stats(session, user_session)
    statistics = session.get(MilestoneGroupAgeScoreCollection, 1)
    assert statistics.scores[child_age].count == 0
    assert statistics.scores[child_age].mean == 0
    assert statistics.scores[child_age].stddev == 0

    # still not enough stats to give feedback
    feedback = compute_milestonegroup_feedback_summary(
        session, session.get(MilestoneAnswerSession, 1)
    )
    assert feedback[1] == TrafficLight.invalid.value
    assert len(feedback) == 1
    feedback = compute_milestonegroup_feedback_summary(
        session, session.get(MilestoneAnswerSession, 2)
    )
    assert feedback[1] == TrafficLight.invalid.value
    assert len(feedback) == 1


def test_compute_summary_milestonegroup_feedback_for_answersession_no_existing_stat(
    session,
):
    feedback = compute_milestonegroup_feedback_summary(
        session, session.get(MilestoneAnswerSession, 3)
    )

    assert len(feedback) == 1
    assert feedback[2] == TrafficLight.invalid.value


@pytest.mark.asyncio
async def test_compute_detailed_milestonegroup_feedback_for_answersession(
    session, user_session
):
    feedback = compute_milestonegroup_feedback_detailed(
        session, session.get(MilestoneAnswerSession, 1)
    )
    assert len(feedback) == 1
    assert len(feedback[1]) == 2
    # milestone 1 expected age 6, child age 8, answer 1 -> yellow
    assert feedback[1][1] == TrafficLight.yellow.value
    # milestone 2 expected age 12, child age 8 -> green
    assert feedback[1][2] == TrafficLight.green.value


class FlatCurve:
    """A milestone age curve with the same mean answer at every age."""

    def mean_answer(self, age: int) -> float:
        return 1.5


def test_compute_summary_feedback_needs_every_milestone_answered(
    session, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(
        "mondey_backend.routers.scores.get_milestone_curves",
        lambda session: {milestone_id: FlatCurve() for milestone_id in range(1, 6)},
    )
    child_age = 9
    for milestone_group_id in [1, 2]:
        # mean 1.5, stddev ~0.5
        session.merge(
            MilestoneGroupAgeScore(
                age=child_age,
                milestone_group_id=milestone_group_id,
                count=10,
                sum_score=15.0,
                sum_squaredscore=25.0,
            )
        )
    session.commit()

    def current_answers(answers: dict[int, tuple[int, int]]) -> MilestoneAnswerSession:
        # an unsaved round dated now, as for the current feedback, for 9 month old child 1
        answer_session = MilestoneAnswerSession(
            child_id=1,
            user_id=3,
            created_at=datetime.datetime.now(datetime.UTC),
            expired=False,
            completed=False,
            included_in_statistics=False,
        )
        answer_session.answers = {
            milestone_id: MilestoneAnswer(
                child_id=1,
                milestone_id=milestone_id,
                milestone_group_id=group_id,
                answer=answer,
            )
            for milestone_id, (group_id, answer) in answers.items()
        }
        return answer_session

    feedback = compute_milestonegroup_feedback_summary(
        session, current_answers({1: (1, 3), 2: (1, 3), 4: (2, -1)})
    )
    # milestone 4 has not been answered yet, so there is no feedback for its group
    assert feedback == {1: TrafficLight.green.value, 2: TrafficLight.invalid.value}
    feedback = compute_milestonegroup_feedback_summary(
        session, current_answers({1: (1, 3), 2: (1, 3), 4: (2, 3)})
    )
    assert feedback == {1: TrafficLight.green.value, 2: TrafficLight.green.value}
    # an unanswered milestone gets no detailed feedback
    detailed = compute_milestonegroup_feedback_detailed(
        session, current_answers({1: (1, 3), 2: (1, -1)})
    )
    assert detailed == {1: {1: TrafficLight.green.value}}
