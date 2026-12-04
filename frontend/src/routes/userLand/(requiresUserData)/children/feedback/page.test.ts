import {
	cleanup,
	fireEvent,
	render,
	screen,
	waitFor,
} from "@testing-library/svelte";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

vi.hoisted(() => {
	window.matchMedia = vi.fn().mockReturnValue({
		addEventListener: vi.fn(),
		matches: false,
		removeEventListener: vi.fn(),
	});
});

const mocks = vi.hoisted(() => ({
	getAdminSettings: vi.fn(),
	getChildren: vi.fn(),
	getCompletedMilestoneAnswerSessions: vi.fn(),
	getDetailedFeedbackForAnswersession: vi.fn(),
	getMilestonegroupsForSession: vi.fn(),
	getSummaryFeedbackForAnswersession: vi.fn(),
}));

vi.mock("#lib/client/index.ts", () => mocks);
vi.mock("$app/navigation", () => ({ goto: vi.fn() }));
vi.mock("#lib/stores/childrenStore.svelte.ts", () => ({
	currentChild: {
		id: 1,
		name: "Emma",
		month: 1,
		year: 2025,
		load_data: vi.fn(),
	},
}));
vi.mock("#lib/stores/userStore.svelte.ts", () => ({
	user: { id: 1, data: { id: 1 } },
}));

import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { translationIds as tr } from "#lib/translations.ts";
import FeedbackPage from "./+page.svelte";

const sessions = {
	1: {
		id: 1,
		created_at: new Date().toISOString(),
		completed_at: new Date().toISOString(),
	},
};

describe("the feedback page", () => {
	const printWindow = {
		document: { write: vi.fn(), close: vi.fn() },
		print: vi.fn(),
		close: vi.fn(),
	};

	beforeEach(() => {
		vi.resetAllMocks();
		alertStore.hideAlert();
		vi.spyOn(window, "open").mockReturnValue(printWindow as unknown as Window);
		mocks.getAdminSettings.mockResolvedValue({
			data: {
				hide_milestone_feedback: false,
				hide_milestone_group_feedback: false,
				hide_all_feedback: false,
			},
		});
		mocks.getCompletedMilestoneAnswerSessions.mockResolvedValue({
			data: sessions,
		});
		mocks.getChildren.mockResolvedValue({
			data: [
				{
					id: 1,
					active_answer_session: false,
					session_remaining_seconds: 0,
					session_duration_seconds: 7 * 24 * 60 * 60,
				},
			],
		});
		mocks.getMilestonegroupsForSession.mockResolvedValue({
			data: {
				10: {
					id: 10,
					text: { de: { title: "Movement" } },
					milestones: [
						{ id: 100, text: { de: { title: "Walking" } } },
						{ id: 101, text: { de: { title: "Running" } } },
					],
				},
			},
		});
		mocks.getSummaryFeedbackForAnswersession.mockResolvedValue({
			data: { 10: 0 },
		});
		mocks.getDetailedFeedbackForAnswersession.mockResolvedValue({ data: {} });
	});

	afterEach(() => {
		cleanup();
		vi.restoreAllMocks();
		vi.useRealTimers();
	});

	async function printReport() {
		render(FeedbackPage);
		await fireEvent.click(
			await screen.findByRole("button", { name: tr.milestone.printReport }),
		);
		await waitFor(() => expect(printWindow.print).toHaveBeenCalledOnce());
		return printWindow.document.write.mock.calls[0][0] as string;
	}

	it("shows a feedback card without an expand button when it has no details", async () => {
		mocks.getSummaryFeedbackForAnswersession.mockResolvedValue({
			data: { 10: 1 },
		});
		render(FeedbackPage);
		await screen.findByText("Movement");
		expect(screen.queryByRole("button", { name: "Movement" })).toBeNull();
	});

	it("toggles feedback details while keeping the status icon and click area stable", async () => {
		mocks.getDetailedFeedbackForAnswersession.mockResolvedValue({
			data: { 10: { 100: 0 } },
		});
		render(FeedbackPage);
		const card = await screen.findByRole("button", { name: "Movement" });
		const statusIcon = card.querySelector(".text-feedback-1");
		expect(statusIcon).not.toBeNull();
		expect(card.className).not.toContain("hover:scale-");
		expect(card.getAttribute("aria-expanded")).toBe("false");
		await fireEvent.click(card);
		await screen.findByText("Walking");
		expect(card.getAttribute("aria-expanded")).toBe("true");
		expect(card.querySelector(".text-feedback-1")).toBe(statusIcon);
		expect(card.className).not.toContain("hover:scale-");
		await fireEvent.click(card);
		expect(card.getAttribute("aria-expanded")).toBe("false");
	});

	it("hides the print button when all feedback is disabled", async () => {
		mocks.getAdminSettings.mockResolvedValue({
			data: { hide_all_feedback: true },
		});
		mocks.getSummaryFeedbackForAnswersession.mockResolvedValue({ data: {} });
		render(FeedbackPage);
		await screen.findByRole("heading", { name: tr.milestone.feedbackTitle });
		expect(
			screen.queryByRole("button", { name: tr.milestone.printReport }),
		).toBeNull();
	});

	it("hides the print button when there are no completed observations", async () => {
		mocks.getCompletedMilestoneAnswerSessions.mockResolvedValue({ data: {} });
		render(FeedbackPage);
		await screen.findByText(tr.milestone.noFeedback);
		expect(
			screen.queryByRole("button", { name: tr.milestone.printReport }),
		).toBeNull();
	});

	it("shows the same completion date in the historical tab and the update message", async () => {
		vi.setSystemTime(new Date(2025, 2, 12, 12));
		mocks.getCompletedMilestoneAnswerSessions.mockResolvedValue({
			data: {
				1: {
					id: 1,
					created_at: new Date(2025, 1, 8, 12).toISOString(),
					completed_at: new Date(2025, 1, 11, 12).toISOString(),
				},
			},
		});
		mocks.getChildren.mockResolvedValue({
			data: [
				{
					id: 2,
					active_answer_session: true,
					session_remaining_seconds: 86400,
					session_duration_seconds: 7 * 24 * 60 * 60,
				},
				{
					id: 1,
					active_answer_session: true,
					session_remaining_seconds: 172800,
					session_duration_seconds: 7 * 24 * 60 * 60,
				},
			],
		});
		render(FeedbackPage);
		await screen.findByRole("tab", { name: "11.02.2025" });
		await screen.findByText(
			"Die Daten wurden zuletzt am 11.02.2025 aktualisiert. Um ein neues Feedback für einzelne Entwicklungsbereiche zu erhalten, prüfen Sie bitte bis zum 14.03.2025 alle Meilensteine erneut.",
		);
	});

	it("uses the backfilled completion date and the configured duration for a new round", async () => {
		vi.setSystemTime(new Date(2025, 2, 12, 12));
		mocks.getCompletedMilestoneAnswerSessions.mockResolvedValue({
			data: {
				1: {
					id: 1,
					created_at: new Date(2025, 1, 8, 12).toISOString(),
					completed_at: new Date(2025, 1, 22, 12).toISOString(),
				},
			},
		});
		render(FeedbackPage);
		await screen.findByText(
			"Die Daten wurden zuletzt am 22.02.2025 aktualisiert. Um ein neues Feedback für einzelne Entwicklungsbereiche zu erhalten, prüfen Sie bitte bis zum 19.03.2025 alle Meilensteine erneut.",
		);
	});

	it("prints group summaries when detailed feedback is disabled", async () => {
		mocks.getAdminSettings.mockResolvedValue({
			data: { hide_milestone_feedback: true },
		});
		const report = await printReport();
		expect(report).toContain(tr.milestone.reportTitle);
		expect(report).toContain("Emma");
		expect(report).toContain("Movement");
		expect(report).toContain(tr.milestone.recommendWatch);
		expect(report).not.toContain("undefined");
	});

	it("prints groups with no detailed entries even when details are enabled", async () => {
		const report = await printReport();
		expect(report).toContain("Movement");
		expect(alertStore.isAlertShown).toBe(false);
	});

	it("still includes negative milestone feedback and filters positive feedback", async () => {
		mocks.getDetailedFeedbackForAnswersession.mockResolvedValue({
			data: { 10: { 100: -1, 101: 1 } },
		});
		const report = await printReport();
		expect(report).toContain("Walking");
		expect(report).toContain(tr.milestone.recommendHelpShort);
		expect(report).not.toContain("Running");
	});

	it("aborts on a historical feedback load failure and can retry", async () => {
		render(FeedbackPage);
		const button = await screen.findByRole("button", {
			name: tr.milestone.printReport,
		});
		mocks.getCompletedMilestoneAnswerSessions.mockResolvedValue({
			data: {
				...sessions,
				2: {
					id: 2,
					created_at: "2020-01-01T00:00:00Z",
					completed_at: "2020-01-02T00:00:00Z",
				},
			},
		});
		mocks.getDetailedFeedbackForAnswersession.mockImplementation(
			async ({ path }) =>
				path.answersession_id === 2
					? { error: { detail: "Failed" } }
					: { data: {} },
		);
		await fireEvent.click(button);
		await waitFor(() => expect(printWindow.close).toHaveBeenCalledOnce());
		expect(printWindow.print).not.toHaveBeenCalled();
		expect(printWindow.document.write).not.toHaveBeenCalled();
		expect(alertStore.message).toBe(tr.milestone.feedbackLoadingError);

		mocks.getDetailedFeedbackForAnswersession.mockResolvedValue({ data: {} });
		await fireEvent.click(button);
		await waitFor(() => expect(printWindow.print).toHaveBeenCalledOnce());
		expect(printWindow.document.write.mock.calls[0][0]).toContain("1-1-2020");
	});

	it("opens the print window before waiting for report data", async () => {
		render(FeedbackPage);
		const button = await screen.findByRole("button", {
			name: tr.milestone.printReport,
		});
		let resolveReport!: (value: { data: typeof sessions }) => void;
		mocks.getCompletedMilestoneAnswerSessions.mockReturnValue(
			new Promise((resolve) => {
				resolveReport = resolve;
			}),
		);
		await fireEvent.click(button);
		expect(window.open).toHaveBeenCalledOnce();
		expect(printWindow.print).not.toHaveBeenCalled();
		resolveReport({ data: sessions });
		await waitFor(() => expect(printWindow.print).toHaveBeenCalledOnce());
	});
});
