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
	getCompletedMilestoneAnswerSessions: vi.fn(),
	getDetailedFeedbackForAnswersession: vi.fn(),
	getDetailedFeedbackForCurrentAnswers: vi.fn(),
	getMilestonegroupsForCurrentAnswers: vi.fn(),
	getMilestonegroupsForSession: vi.fn(),
	getSummaryFeedbackForAnswersession: vi.fn(),
	getSummaryFeedbackForCurrentAnswers: vi.fn(),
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
		const milestoneGroups = {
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
		};
		for (const getMilestoneGroups of [
			mocks.getMilestonegroupsForSession,
			mocks.getMilestonegroupsForCurrentAnswers,
		]) {
			getMilestoneGroups.mockResolvedValue(milestoneGroups);
		}
		mocks.getSummaryFeedbackForAnswersession.mockResolvedValue({
			data: { 10: 0 },
		});
		mocks.getSummaryFeedbackForCurrentAnswers.mockResolvedValue({
			data: { 10: 0 },
		});
		mocks.getDetailedFeedbackForAnswersession.mockResolvedValue({ data: {} });
		mocks.getDetailedFeedbackForCurrentAnswers.mockResolvedValue({ data: {} });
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
		mocks.getSummaryFeedbackForCurrentAnswers.mockResolvedValue({
			data: { 10: 1 },
		});
		render(FeedbackPage);
		await screen.findByText("Movement");
		expect(screen.queryByRole("button", { name: "Movement" })).toBeNull();
	});

	it("toggles feedback details while keeping the status icon and click area stable", async () => {
		mocks.getDetailedFeedbackForCurrentAnswers.mockResolvedValue({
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
		mocks.getSummaryFeedbackForCurrentAnswers.mockResolvedValue({ data: {} });
		render(FeedbackPage);
		await screen.findByRole("heading", { name: tr.milestone.feedbackTitle });
		expect(
			screen.queryByRole("button", { name: tr.milestone.printReport }),
		).toBeNull();
	});

	it("hides the print button when there are no completed observations", async () => {
		mocks.getCompletedMilestoneAnswerSessions.mockResolvedValue({ data: {} });
		render(FeedbackPage);
		// the current feedback is still shown
		await screen.findByText("Movement");
		expect(
			screen.queryByRole("button", { name: tr.milestone.printReport }),
		).toBeNull();
	});

	it("shows the current feedback first, then the completed rounds", async () => {
		mocks.getCompletedMilestoneAnswerSessions.mockResolvedValue({
			data: {
				1: {
					id: 1,
					created_at: new Date(2025, 1, 8, 12).toISOString(),
					completed_at: new Date(2025, 1, 11, 12).toISOString(),
				},
			},
		});
		mocks.getSummaryFeedbackForAnswersession.mockResolvedValue({
			data: { 10: -1 },
		});
		render(FeedbackPage);
		const tabs = await screen.findAllByRole("tab");
		expect(tabs.map((tab) => tab.textContent?.trim())).toEqual([
			tr.milestone.current,
			"11.02.2025",
		]);
		expect(tabs[0].getAttribute("aria-selected")).toBe("true");
		await screen.findByText(tr.milestone.recommendWatch);
		for (const getCurrentFeedback of [
			mocks.getMilestonegroupsForCurrentAnswers,
			mocks.getSummaryFeedbackForCurrentAnswers,
			mocks.getDetailedFeedbackForCurrentAnswers,
		]) {
			expect(getCurrentFeedback).toHaveBeenCalledWith({
				path: { child_id: 1 },
			});
		}
		expect(mocks.getSummaryFeedbackForAnswersession).not.toHaveBeenCalled();

		await fireEvent.click(tabs[1]);
		await screen.findByText(tr.milestone.recommendHelp);
		expect(mocks.getSummaryFeedbackForAnswersession).toHaveBeenCalledWith({
			path: { answersession_id: 1 },
		});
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
