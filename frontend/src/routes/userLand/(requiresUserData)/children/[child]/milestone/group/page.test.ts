import {
	cleanup,
	fireEvent,
	render,
	screen,
	waitFor,
} from "@testing-library/svelte";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

vi.hoisted(() => {
	window.matchMedia = vi.fn().mockReturnValue({
		addEventListener: vi.fn(),
		matches: false,
		removeEventListener: vi.fn(),
	});
});

const mocks = vi.hoisted(() => ({
	completeMilestoneAnswerSession: vi.fn(),
	getAdminSettings: vi.fn(),
	getContinuousMilestoneAnswers: vi.fn(),
	getContinuousMilestoneGroups: vi.fn(),
	getCurrentMilestoneAnswerSession: vi.fn(),
	getMilestoneGroups: vi.fn(),
}));

vi.mock("#lib/client/index.ts", () => mocks);
vi.mock("#lib/stores/userStore.svelte.ts", () => ({ user: {} }));

import { url, child, goto, params } from "#lib/mockNavigation.ts";
import type { MilestonePageData } from "#lib/navigation.ts";
import { translationIds as tr } from "#lib/translations.ts";
import { load } from "../+layout";
import MilestoneGroupPage from "./+page.svelte";

function loadGroups(mode: string) {
	url.href = `http://localhost/userLand/children/1/milestone/group?mode=${mode}`;
	return load({ url, parent: async () => ({ child }) } as unknown as Parameters<
		typeof load
	>[0]);
}

async function renderGroups(mode: "round" | "continuous" = "round") {
	const result = await loadGroups(mode);
	render(MilestoneGroupPage, {
		data: { child, ...result } as MilestonePageData,
		params,
	});
}

const deadline = new Date(2026, 11, 9, 12).toISOString();

beforeEach(() => {
	vi.resetAllMocks();
	mocks.getAdminSettings.mockResolvedValue({ data: {} });
	mocks.getMilestoneGroups.mockResolvedValue({ data: [] });
});

afterEach(cleanup);

it("shows the deadline and hides completion until the round can be completed", async () => {
	mocks.getCurrentMilestoneAnswerSession.mockResolvedValue({
		data: {
			id: 42,
			can_complete: false,
			deadline,
		},
	});
	await renderGroups();
	await screen.findByRole("heading", {
		name: tr.milestone.milestoneGroupSelectionHint,
	});
	expect(
		screen.getByText(tr.milestone.milestoneGroupProgressHint),
	).toBeTruthy();
	await screen.findByText(
		"Für ein neues Feedback müssen bis zum 09.12.2026 alle Meilensteine bewertet sein.",
	);
	expect(
		screen.queryByRole("button", { name: tr.milestone.completeRound }),
	).toBeNull();
});

it("submits completion once and opens feedback", async () => {
	mocks.getCurrentMilestoneAnswerSession.mockResolvedValue({
		data: { id: 42, can_complete: true, deadline },
	});
	const request = Promise.withResolvers<{ data: { id: number } }>();
	mocks.completeMilestoneAnswerSession.mockReturnValue(request.promise);
	await renderGroups();
	const button = await screen.findByRole("button", {
		name: tr.milestone.completeRound,
	});
	expect(button.parentElement?.classList.contains("justify-start")).toBe(true);
	expect(button.hasAttribute("disabled")).toBe(false);
	await fireEvent.click(button);
	expect(button.hasAttribute("disabled")).toBe(true);
	await fireEvent.click(button);
	expect(mocks.completeMilestoneAnswerSession).toHaveBeenCalledExactlyOnceWith({
		path: { milestone_answer_session_id: 42 },
	});
	expect(goto).not.toHaveBeenCalled();
	request.resolve({ data: { id: 42 } });
	await waitFor(() =>
		expect(goto).toHaveBeenCalledWith("/userLand/children/1/feedback"),
	);
});

it("has no deadline or completion in continuous observation", async () => {
	mocks.getContinuousMilestoneGroups.mockResolvedValue({
		data: [
			{
				id: 1,
				text: { de: { title: "Bewegung", desc: "" } },
				milestones: [{ id: 1 }, { id: 2 }],
			},
		],
	});
	mocks.getContinuousMilestoneAnswers.mockResolvedValue({
		data: {
			child_id: 1,
			answers: {
				1: { milestone_id: 1, answer: 3 },
				2: { milestone_id: 2, answer: -1 },
			},
		},
	});
	await renderGroups("continuous");
	await screen.findByText(tr.milestone.continuousObservationHint);
	expect(
		screen.getByText(tr.milestone.continuousObservationProgressHint),
	).toBeTruthy();
	expect(screen.getByText("Bewegung")).toBeTruthy();
	expect(
		screen.queryByText(tr.milestone.milestoneGroupProgressHint),
	).toBeNull();
	expect(screen.queryByText(/Für ein neues Feedback/)).toBeNull();
	expect(
		screen.queryByRole("button", { name: tr.milestone.completeRound }),
	).toBeNull();
	for (const getContinuous of [
		mocks.getContinuousMilestoneGroups,
		mocks.getContinuousMilestoneAnswers,
	]) {
		expect(getContinuous).toHaveBeenCalledWith({ path: { child_id: 1 } });
	}
	// continuous observation does not start a round
	expect(mocks.getCurrentMilestoneAnswerSession).not.toHaveBeenCalled();
	expect(mocks.getMilestoneGroups).not.toHaveBeenCalled();
});

it("does not start a round when the mode is missing or invalid", async () => {
	for (const mode of ["", "invalid"]) {
		await expect(loadGroups(mode)).rejects.toMatchObject({
			status: 307,
			location: "/userLand/children/1",
		});
	}
	expect(mocks.getMilestoneGroups).not.toHaveBeenCalled();
	expect(mocks.getContinuousMilestoneGroups).not.toHaveBeenCalled();
});
