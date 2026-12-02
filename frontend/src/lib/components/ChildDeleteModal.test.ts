import { fireEvent, render, screen, waitFor } from "@testing-library/svelte";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.hoisted(() => {
	window.matchMedia = vi.fn().mockReturnValue({
		addEventListener: vi.fn(),
		matches: false,
		removeEventListener: vi.fn(),
	});
});

const mocks = vi.hoisted(() => ({
	deleteChild: vi.fn(),
	getChildSharing: vi.fn(),
	goto: vi.fn(),
}));

vi.mock("#lib/client/index.ts", () => ({
	deleteChild: mocks.deleteChild,
	getChildSharing: mocks.getChildSharing,
}));
vi.mock("$app/navigation", () => ({ goto: mocks.goto }));
vi.mock("#lib/stores/childrenStore.svelte.ts", () => ({
	currentChild: { id: 1 },
}));
vi.mock("#lib/i18n.svelte.ts", () => ({
	i18n: { tr: { childData: {}, childSharing: {} } },
}));

import ChildDeleteModal from "#lib/components/ChildDeleteModal.svelte";
import { translationIds } from "#lib/translations.ts";

const confirmLabel = translationIds.childData.deleteChildConfirm;

async function typeConfirmCode() {
	await fireEvent.input(await screen.findByRole("textbox"), {
		target: { value: translationIds.childData.deleteChildConfirmCode },
	});
}

describe("child delete modal", () => {
	beforeEach(() => {
		vi.clearAllMocks();
		mocks.deleteChild.mockResolvedValue({ data: { ok: true, dry_run: false } });
	});

	it("requires the owner of a shared child to choose a new owner", async () => {
		mocks.getChildSharing.mockResolvedValue({
			data: {
				is_owner: true,
				owner_email: "owner@example.com",
				observers: [{ user_id: 2, email: "two@example.com" }],
				invitations: [],
			},
		});
		render(ChildDeleteModal, { childId: 1, open: true });

		const inheritor = await screen.findByLabelText(
			translationIds.childSharing.inheritor,
		);
		const confirm = screen.getByRole<HTMLButtonElement>("button", {
			name: confirmLabel,
		});
		expect(confirm.disabled).toBe(true);
		// no counts of answers, which are no longer deleted
		expect(screen.queryByText(/Antworten/)).toBeNull();

		await fireEvent.change(inheritor, { target: { value: "2" } });
		expect(confirm.disabled).toBe(true);
		await typeConfirmCode();
		await waitFor(() => expect(confirm.disabled).toBe(false));
		screen.getByText(/two@example.com übergeben/);
		await fireEvent.click(confirm);
		await waitFor(() =>
			expect(mocks.deleteChild).toHaveBeenCalledWith({
				path: { child_id: 1 },
				query: { dry_run: false, inheritor_id: 2 },
			}),
		);
		expect(mocks.goto).toHaveBeenCalledWith("/userLand/children");
	});

	it("lets an observer remove the child without choosing anyone", async () => {
		mocks.getChildSharing.mockResolvedValue({
			data: {
				is_owner: false,
				owner_email: "owner@example.com",
				observers: [],
				invitations: [],
			},
		});
		render(ChildDeleteModal, { childId: 1, open: true });

		await screen.findByText(translationIds.childSharing.leaveNotice);
		expect(
			screen.queryByLabelText(translationIds.childSharing.inheritor),
		).toBeNull();
		const confirm = screen.getByRole<HTMLButtonElement>("button", {
			name: confirmLabel,
		});
		// only the confirmation word is needed
		expect(confirm.disabled).toBe(true);
		await typeConfirmCode();
		await waitFor(() => expect(confirm.disabled).toBe(false));
		await fireEvent.click(confirm);
		await waitFor(() =>
			expect(mocks.deleteChild).toHaveBeenCalledWith({
				path: { child_id: 1 },
				query: { dry_run: false, inheritor_id: undefined },
			}),
		);
	});

	it("tells the owner of an unshared child that its data is retained", async () => {
		mocks.getChildSharing.mockResolvedValue({
			data: {
				is_owner: true,
				owner_email: "owner@example.com",
				observers: [],
				invitations: [],
			},
		});
		render(ChildDeleteModal, { childId: 1, open: true });

		await screen.findByText(
			translationIds.childData.deleteChildRetentionNotice,
		);
	});
});
