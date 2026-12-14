import {
	cleanup,
	fireEvent,
	render,
	screen,
	waitFor,
} from "@testing-library/svelte";
import { afterEach, expect, it, vi } from "vitest";

vi.hoisted(() => {
	window.matchMedia = vi.fn().mockReturnValue({
		addEventListener: vi.fn(),
		matches: false,
		removeEventListener: vi.fn(),
	});
});

const mocks = vi.hoisted(() => ({
	createChild: vi.fn(),
	deleteChild: vi.fn(),
	deleteChildImage: vi.fn(),
	getAdminSettings: vi.fn(),
	getChildImage: vi.fn(),
	getChildQuestions: vi.fn(),
	getChildSharing: vi.fn(),
	getChildren: vi.fn(),
	getCurrentChildAnswers: vi.fn(),
	updateChild: vi.fn(),
	updateCurrentChildAnswers: vi.fn(),
	uploadChildImage: vi.fn(),
}));

vi.mock("#lib/client/index.ts", () => mocks);
vi.mock("#lib/stores/userStore.svelte.ts", () => ({ user: {} }));

import { url, goto } from "#lib/mockNavigation.ts";
import { translationIds as tr } from "#lib/translations.ts";
import ChildProfile from "./ChildProfile.svelte";

const child = {
	id: 42,
	name: "Test child",
	birth_month: 5,
	birth_year: 2024,
	has_image: false,
};

afterEach(() => {
	url.href = "http://localhost/";
	cleanup();
	vi.resetAllMocks();
});

function mockChild() {
	mocks.getAdminSettings.mockResolvedValue({ data: {} });
	mocks.getChildren.mockResolvedValue({ data: [] });
	mocks.getChildSharing.mockResolvedValue({
		data: { is_owner: true, observers: [], invitations: [] },
	});
	mocks.getChildQuestions.mockResolvedValue({ data: [] });
	mocks.getCurrentChildAnswers.mockResolvedValue({ data: {} });
}

it("answers milestones in a round or in continuous observation", async () => {
	mockChild();
	render(ChildProfile, { child });
	const continuousButton = await screen.findByRole("button", {
		name: tr.childData.continuousObservationButtonLabel,
	});
	const stocktakeButton = screen.getByRole("button", {
		name: tr.childData.stocktakeButtonLabel,
	});
	// continuous observation comes first
	expect(
		continuousButton.compareDocumentPosition(stocktakeButton) &
			Node.DOCUMENT_POSITION_FOLLOWING,
	).toBeTruthy();
	await fireEvent.click(continuousButton);
	expect(goto).toHaveBeenLastCalledWith(
		"/userLand/children/42/milestone/group?mode=continuous",
	);
	await fireEvent.click(stocktakeButton);
	expect(goto).toHaveBeenLastCalledWith(
		"/userLand/children/42/milestone/group?mode=round",
	);
});

it("shows the deadline of the open round", async () => {
	vi.useFakeTimers({ now: new Date(2026, 11, 1, 12), toFake: ["Date"] });
	mockChild();
	mocks.getChildren.mockResolvedValue({
		data: [
			{ id: 41, active_answer_session: true, session_remaining_seconds: 86400 },
			{
				id: 42,
				active_answer_session: true,
				session_remaining_seconds: 3 * 86400,
			},
		],
	});
	render(ChildProfile, { child });
	await screen.findByRole("button", {
		name: "Bestandsaufnahme fortsetzen (bis 04.12.2026)",
	});
	vi.useRealTimers();
});

it("opens the editor with saved answers and blank fields for unanswered questions", async () => {
	mocks.getAdminSettings.mockResolvedValue({ data: {} });
	mocks.getChildren.mockResolvedValue({ data: [] });
	mocks.getChildSharing.mockResolvedValue({
		data: {
			is_owner: true,
			observers: [],
			invitations: [],
		},
	});
	mocks.getChildQuestions.mockResolvedValue({
		data: [
			{
				id: 1,
				component: "input",
				text: { de: { question: "Lieblingsspiel", options_json: "" } },
			},
			{
				id: 2,
				component: "input",
				text: { de: { question: "Neue Frage", options_json: "" } },
			},
		],
	});
	mocks.getCurrentChildAnswers.mockResolvedValue({
		data: { 1: { question_id: 1, answer: "Bauklötze", additional_answer: "" } },
	});
	const { container } = render(ChildProfile, { child });
	const editButton = await waitFor(() => {
		const button = container.querySelector(
			`button[aria-roledescription="${tr.admin.edit}"]`,
		);
		if (!button) throw new Error("Waiting for the child edit button");
		return button;
	});
	await fireEvent.click(editButton);

	await screen.findByText("Neue Frage");
	expect(screen.getByDisplayValue("Bauklötze")).toBeDefined();
	expect(screen.getByText("Mai 2024")).toBeDefined();
	expect(screen.queryByTestId("birthMonth")).toBeNull();
	expect(screen.queryByTestId("birthYear")).toBeNull();
	expect(
		screen.getByRole("button", { name: tr.childData.submitButtonLabel }),
	).toBeDefined();
});

it("retrying a failed save updates the child it already created", async () => {
	mockChild();
	mocks.createChild.mockResolvedValue({ data: { id: 57 } });
	mocks.updateChild.mockResolvedValue({ data: {} });
	mocks.updateCurrentChildAnswers
		.mockResolvedValueOnce({ error: { detail: "failed" } })
		.mockResolvedValueOnce({ data: {} });
	const { container } = render(ChildProfile, { child: null });
	await screen.findByRole("button", { name: tr.childData.submitButtonLabel });
	const form = container.querySelector("form") as HTMLFormElement;

	await fireEvent.submit(form);
	await waitFor(() =>
		expect(mocks.updateCurrentChildAnswers).toHaveBeenCalledTimes(1),
	);
	expect(goto).not.toHaveBeenCalled();

	await fireEvent.submit(form);
	await waitFor(() => expect(goto).toHaveBeenCalledWith("/userLand/children"));
	expect(mocks.createChild).toHaveBeenCalledTimes(1);
	expect(mocks.updateChild).toHaveBeenCalledWith({
		body: expect.objectContaining({ id: 57 }),
	});
	expect(mocks.updateCurrentChildAnswers).toHaveBeenLastCalledWith({
		body: {},
		path: { child_id: 57 },
	});
});

it("leaving the editor without saving discards the changes", async () => {
	mockChild();
	url.href = "http://localhost/userLand/children/42";
	const { container } = render(ChildProfile, { child });
	const editButton = await waitFor(() => {
		const button = container.querySelector(
			`button[aria-roledescription="${tr.admin.edit}"]`,
		);
		if (!button) throw new Error("Waiting for the child edit button");
		return button;
	});
	await fireEvent.click(editButton);
	expect(url.searchParams.get("edit")).toBe("1");
	await fireEvent.input(await screen.findByDisplayValue("Test child"), {
		target: { value: "Max" },
	});
	expect(screen.getByRole("heading", { name: /Max/ })).toBeDefined();

	// the browser's back button removes the edit mode from the URL
	url.searchParams.delete("edit");
	await screen.findByRole("heading", { name: /Test child/ });
	expect(screen.queryByRole("heading", { name: /Max/ })).toBeNull();
	expect(mocks.updateChild).not.toHaveBeenCalled();
});
