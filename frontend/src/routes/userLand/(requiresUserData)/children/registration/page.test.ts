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
	getChild: vi.fn(),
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
vi.mock("$app/navigation", () => ({ goto: vi.fn() }));
vi.mock("#lib/stores/childrenStore.svelte.ts", () => ({
	currentChild: { id: 42, load_data: vi.fn() },
}));
vi.mock("#lib/stores/userStore.svelte.ts", () => ({ user: {} }));

import { goto } from "$app/navigation";
import { contentStore } from "#lib/stores/contentStore.svelte.ts";
import { translationIds as tr } from "#lib/translations.ts";
import ChildRegistrationPage from "./+page.svelte";

afterEach(() => {
	cleanup();
	vi.resetAllMocks();
});

function mockChild() {
	mocks.getAdminSettings.mockResolvedValue({ data: {} });
	mocks.getChildren.mockResolvedValue({ data: [] });
	mocks.getChildSharing.mockResolvedValue({
		data: { is_owner: true, observers: [], invitations: [] },
	});
	mocks.getChild.mockResolvedValue({
		data: {
			id: 42,
			name: "Test child",
			birth_month: 5,
			birth_year: 2024,
			has_image: false,
		},
	});
	mocks.getChildQuestions.mockResolvedValue({ data: [] });
	mocks.getCurrentChildAnswers.mockResolvedValue({ data: {} });
}

it("answers milestones in a round or in continuous observation", async () => {
	mockChild();
	render(ChildRegistrationPage);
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
	expect(contentStore.continuousObservation).toBe(true);
	expect(goto).toHaveBeenLastCalledWith("/userLand/milestone/group");
	await fireEvent.click(stocktakeButton);
	expect(contentStore.continuousObservation).toBe(false);
	expect(goto).toHaveBeenLastCalledWith("/userLand/milestone/group");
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
	render(ChildRegistrationPage);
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
	mocks.getChild.mockResolvedValue({
		data: {
			id: 42,
			name: "Test child",
			birth_month: 5,
			birth_year: 2024,
			has_image: false,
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
	const { container } = render(ChildRegistrationPage);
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
