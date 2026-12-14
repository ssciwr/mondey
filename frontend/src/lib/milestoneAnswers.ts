// Loading and saving the milestone answers that the milestone pages edit: either those
// of the child's open observation round (Bestandsaufnahme), or in continuous observation
// the latest answers, which are not part of any round.
import {
	type CurrentMilestoneAnswerSessionPublic,
	type MilestoneAnswerPublic,
	addContinuousMilestoneAnswer,
	getContinuousMilestoneAnswers,
	getCurrentMilestoneAnswerSession,
	updateMilestoneAnswer,
} from "#lib/client/index.ts";
import type { ObservationMode } from "#lib/navigation.ts";

export type MilestoneAnswersToEdit = {
	// by milestone id: the milestones to answer, -1 if not answered yet
	answers: { [key: string]: MilestoneAnswerPublic };
	// the open round, or null in continuous observation
	round: CurrentMilestoneAnswerSessionPublic | null;
};

type Result<T> =
	| { data: T; error?: undefined }
	| { data?: undefined; error: { detail?: unknown } };

function errorDetail(error: unknown): { detail?: unknown } {
	return { detail: (error as { detail?: unknown } | undefined)?.detail };
}

/** The answers to edit, which starts a round if none is open (except in continuous observation). */
export async function loadMilestoneAnswersToEdit(
	childId: number,
	mode: ObservationMode,
): Promise<Result<MilestoneAnswersToEdit>> {
	const options = { path: { child_id: childId } };
	if (mode === "continuous") {
		const { data, error } = await getContinuousMilestoneAnswers(options);
		if (error || !data) {
			return { error: errorDetail(error) };
		}
		return { data: { answers: data.answers, round: null } };
	}
	const { data, error } = await getCurrentMilestoneAnswerSession(options);
	if (error || !data) {
		return { error: errorDetail(error) };
	}
	return { data: { answers: data.answers, round: data } };
}

/** Save an answer, returning the saved answer. */
export async function saveMilestoneAnswer(
	childId: number,
	toEdit: MilestoneAnswersToEdit,
	milestoneId: number,
	answer: number,
): Promise<Result<MilestoneAnswerPublic>> {
	const body = { milestone_id: milestoneId, answer };
	if (toEdit.round === null) {
		const { data, error } = await addContinuousMilestoneAnswer({
			body,
			path: { child_id: childId },
		});
		return error || !data ? { error: errorDetail(error) } : { data };
	}
	const { data, error } = await updateMilestoneAnswer({
		body,
		path: { milestone_answer_session_id: toEdit.round.id },
	});
	return error || !data ? { error: errorDetail(error) } : { data: data.answer };
}
