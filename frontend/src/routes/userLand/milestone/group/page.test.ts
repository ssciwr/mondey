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
	getCurrentMilestoneAnswerSession: vi.fn(),
	getMilestoneGroups: vi.fn(),
}));

vi.mock("#lib/client/index.ts", () => mocks);
vi.mock("$app/navigation", () => ({ goto: vi.fn() }));
vi.mock("#lib/stores/childrenStore.svelte.ts", () => ({
	currentChild: { id: 1, name: "Emma", load_data: vi.fn() },
}));
vi.mock("#lib/stores/userStore.svelte.ts", () => ({ user: {} }));

import { goto } from "$app/navigation";
import { i18n } from "#lib/i18n.svelte.ts";
import { translationIds as tr } from "#lib/translations.ts";
import MilestoneGroupPage from "./+page.svelte";

beforeEach(() => {
	vi.resetAllMocks();
	mocks.getAdminSettings.mockResolvedValue({ data: {} });
	mocks.getMilestoneGroups.mockResolvedValue({ data: [] });
});

afterEach(() => {
	cleanup();
	vi.restoreAllMocks();
});

it("shows the deadline and hides completion until the round can be completed", async () => {
	mocks.getCurrentMilestoneAnswerSession.mockResolvedValue({
		data: {
			id: 42,
			can_complete: false,
			deadline: new Date(2026, 11, 9, 12).toISOString(),
		},
	});
	render(MilestoneGroupPage);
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

it("omits the progress and deadline hints if the locale has no translations for them", async () => {
	const milestone = { ...tr.milestone };
	Reflect.deleteProperty(milestone, "milestoneGroupProgressHint");
	Reflect.deleteProperty(milestone, "milestoneGroupDeadline");
	vi.spyOn(i18n, "tr", "get").mockReturnValue({ ...tr, milestone });
	mocks.getCurrentMilestoneAnswerSession.mockResolvedValue({
		data: { id: 42, can_complete: true, deadline: new Date().toISOString() },
	});
	render(MilestoneGroupPage);
	await screen.findByRole("button", { name: tr.milestone.completeRound });
	expect(
		screen.queryByText(tr.milestone.milestoneGroupProgressHint),
	).toBeNull();
	expect(
		screen.queryByText(/^Für ein neues Feedback müssen bis zum/),
	).toBeNull();
});

it("submits completion once and opens feedback", async () => {
	mocks.getCurrentMilestoneAnswerSession.mockResolvedValue({
		data: { id: 42, can_complete: true },
	});
	const request = Promise.withResolvers<{ data: { id: number } }>();
	mocks.completeMilestoneAnswerSession.mockReturnValue(request.promise);
	render(MilestoneGroupPage);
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
		expect(goto).toHaveBeenCalledWith("/userLand/children/feedback"),
	);
});
