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
	getOwnedSharedChildren: vi.fn(),
}));

vi.mock("#lib/client/sdk.gen.ts", () => ({
	getOwnedSharedChildren: mocks.getOwnedSharedChildren,
}));
vi.mock("#lib/i18n.svelte.ts", () => ({
	i18n: {
		tr: {
			childSharing: {
				chooseInheritor: "Choose an observer",
			},
			settings: {
				affectedChildren: "children",
				alertTitle: "Error",
				deleteAccountAreYouSure: "Are you sure?",
				deleteAccountCancel: "Cancel",
				deleteAccountConfirm: "Delete account",
				deleteAccountEnterPassword: "Password",
				deleteAccountError: "Could not delete the account",
				deleteAccountInheritors: "Choose who inherits each child",
				deleteAccountIrreversible: "This can't be undone",
				deleteAccountWillAffect: "You will lose access to:",
				placeholder: "",
			},
		},
	},
}));

import DeleteAccountModal from "#lib/components/DeleteAccountModal.svelte";

describe("delete account modal", () => {
	beforeEach(() => {
		vi.clearAllMocks();
	});

	it("requires a new owner for each shared child", async () => {
		mocks.getOwnedSharedChildren.mockResolvedValue({
			data: [
				{
					id: 1,
					name: "Anna",
					observers: [
						{ user_id: 2, email: "two@example.com" },
						{ user_id: 4, email: "four@example.com" },
					],
				},
				{
					id: 3,
					name: "Ben",
					observers: [{ user_id: 2, email: "two@example.com" }],
				},
			],
		});
		const deleteRequest = vi.fn().mockResolvedValue({
			data: { ok: true, dry_run: true, children: { affectedChildren: 1 } },
		});
		render(DeleteAccountModal, {
			open: true,
			deleteRequest,
			afterDelete: vi.fn(),
		});

		const anna = await screen.findByLabelText("Anna");
		const ben = screen.getByLabelText("Ben");
		await fireEvent.input(screen.getByLabelText("Password"), {
			target: { value: "secret" },
		});
		const confirm = screen.getByRole<HTMLButtonElement>("button", {
			name: "Delete account",
		});
		expect(confirm.disabled).toBe(true);

		await fireEvent.change(anna, { target: { value: "4" } });
		expect(confirm.disabled).toBe(true);
		await fireEvent.change(ben, { target: { value: "2" } });
		await waitFor(() => expect(confirm.disabled).toBe(false));

		deleteRequest.mockResolvedValue({ data: { ok: true, dry_run: false } });
		await fireEvent.click(confirm);
		await waitFor(() =>
			expect(deleteRequest).toHaveBeenLastCalledWith(false, "secret", {
				1: 4,
				3: 2,
			}),
		);
	});
});
