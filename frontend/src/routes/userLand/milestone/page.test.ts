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
	getCurrentMilestoneAnswerSession: vi.fn(),
	updateMilestoneAnswer: vi.fn(),
}));

vi.mock("#lib/client/index.ts", () => mocks);
vi.mock("$app/navigation", () => ({ goto: vi.fn() }));
vi.mock("#lib/stores/childrenStore.svelte.ts", () => ({
	currentChild: { id: 1, name: "Emma" },
}));
vi.mock("#lib/stores/userStore.svelte.ts", () => ({ user: {} }));

import { goto } from "$app/navigation";
import { contentStore } from "#lib/stores/contentStore.svelte.ts";
import { translationIds as tr } from "#lib/translations.ts";
import MilestonePage from "./+page.svelte";

const previousAnswerDate = new Date(2026, 10, 23, 12).toISOString();
const currentAnswerDate = new Date(2026, 10, 30, 12).toISOString();
const currentRound = {
	id: 42,
	child_id: 1,
	created_at: currentAnswerDate,
	can_complete: false,
	answers: {
		1: { milestone_id: 1, answer: -1 },
		2: { milestone_id: 2, answer: -1 },
	},
};

beforeEach(() => {
	vi.resetAllMocks();
	contentStore.milestoneIndex = 0;
	contentStore.milestoneGroupData = {
		text: { de: { title: "Bewegung" } },
		milestones: [
			{ id: 1, text: { de: { title: "Gehen" } }, images: [] },
			{ id: 2, text: { de: { title: "Laufen" } }, images: [] },
		],
	};
});

afterEach(cleanup);

it.each([
	{ score: 2, label: tr.milestone.answer2Text },
	{ score: 3, label: tr.milestone.answer3Text },
])(
	"treats the carried-forward score as an answer and can save $label",
	async ({ score, label }) => {
		mocks.getCurrentMilestoneAnswerSession.mockResolvedValue({
			data: {
				...currentRound,
				answers: {
					...currentRound.answers,
					1: {
						milestone_id: 1,
						answer: 2,
						answered_at: previousAnswerDate,
					},
				},
			},
		});
		mocks.updateMilestoneAnswer.mockResolvedValue({
			data: {
				answer: {
					milestone_id: 1,
					answer: score,
					answered_at: currentAnswerDate,
				},
				session_completed: false,
			},
		});
		render(MilestonePage);
		await screen.findByText("Zuletzt bewertet am 23.11.2026");
		expect(mocks.getCurrentMilestoneAnswerSession).toHaveBeenCalledWith({
			path: { child_id: 1 },
		});
		const selectedButton = screen.getByRole("button", {
			name: tr.milestone.answer2Text,
			pressed: true,
		});
		expect(selectedButton.textContent).toContain("✓");
		expect(mocks.updateMilestoneAnswer).not.toHaveBeenCalled();

		await fireEvent.click(screen.getByRole("button", { name: label }));
		await screen.findByRole("heading", { name: "Laufen" });
		expect(mocks.updateMilestoneAnswer).toHaveBeenCalledWith({
			path: { milestone_answer_session_id: currentRound.id },
			body: { milestone_id: 1, answer: score },
		});
		expect(screen.queryByRole("button", { pressed: true })).toBeNull();
		await fireEvent.click(
			screen.getByRole("button", { name: tr.milestone.prev }),
		);
		await screen.findByText("Zuletzt bewertet am 30.11.2026");
		expect(
			screen.getByRole("button", { name: label, pressed: true }).textContent,
		).toContain("✓");
	},
);

it("shows a carried-forward score with no timestamp and can skip it", async () => {
	mocks.getCurrentMilestoneAnswerSession.mockResolvedValue({
		data: {
			...currentRound,
			answers: {
				...currentRound.answers,
				1: {
					milestone_id: 1,
					answer: 1,
					answered_at: null,
				},
			},
		},
	});
	render(MilestonePage);
	const selectedButton = await screen.findByRole("button", {
		name: tr.milestone.answer1Text,
		pressed: true,
	});
	expect(selectedButton.textContent).toContain("✓");
	expect(screen.queryByText(/Zuletzt bewertet/)).toBeNull();
	await fireEvent.click(
		screen.getByRole("button", { name: tr.milestone["answer-1Text"] }),
	);
	await screen.findByRole("heading", { name: "Laufen" });
	expect(mocks.updateMilestoneAnswer).not.toHaveBeenCalled();
});

it("returns to the group overview after the last unanswered milestone", async () => {
	contentStore.milestoneIndex = 1;
	mocks.getCurrentMilestoneAnswerSession.mockResolvedValue({
		data: {
			...currentRound,
			answers: { ...currentRound.answers, 1: { milestone_id: 1, answer: 1 } },
		},
	});
	mocks.updateMilestoneAnswer.mockResolvedValue({
		data: {
			answer: { milestone_id: 2, answer: 2, answered_at: currentAnswerDate },
			session_completed: false,
		},
	});
	render(MilestonePage);
	const answer = await screen.findByRole("button", {
		name: tr.milestone.answer2Text,
	});
	await fireEvent.click(answer);
	await waitFor(() =>
		expect(goto).toHaveBeenCalledExactlyOnceWith("/userLand/milestone/group"),
	);
	expect(mocks.completeMilestoneAnswerSession).not.toHaveBeenCalled();
});
