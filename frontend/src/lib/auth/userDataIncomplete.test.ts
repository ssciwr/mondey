import { beforeEach, describe, expect, it, vi } from "vitest";

type ErrorHandler = (error: unknown) => unknown;

const mocks = vi.hoisted(() => ({
	eject: vi.fn(),
	errorUse: vi.fn(),
	goto: vi.fn(),
	showAlert: vi.fn(),
}));

vi.mock("$app/navigation", () => ({ goto: mocks.goto }));
vi.mock("#lib/client/client.gen.ts", () => ({
	client: {
		interceptors: { error: { eject: mocks.eject, use: mocks.errorUse } },
	},
}));
vi.mock("#lib/i18n.svelte.ts", () => ({
	i18n: {
		tr: {
			userData: {
				incompleteMessage: "Please answer",
				incompleteTitle: "Incomplete",
			},
		},
	},
}));
vi.mock("#lib/stores/alertStore.svelte.ts", () => ({
	alertStore: { showAlert: mocks.showAlert },
}));

import { installUserDataIncompleteHandler } from "#lib/auth/userDataIncomplete.ts";

function installAndGetHandler(): ErrorHandler {
	installUserDataIncompleteHandler();
	return mocks.errorUse.mock.calls[0][0] as ErrorHandler;
}

describe("user data incomplete error handler", () => {
	beforeEach(() => {
		vi.clearAllMocks();
		window.history.replaceState({}, "", "/userLand/milestone?id=4");
	});

	it("redirects to the data form and back to the current page", async () => {
		const navigation = Promise.withResolvers<void>();
		mocks.goto.mockReturnValue(navigation.promise);
		const handler = installAndGetHandler();
		const error = { detail: "USER_DATA_INCOMPLETE" };

		expect(handler(error)).toBe(error);
		expect(mocks.goto).toHaveBeenCalledWith(
			"/userLand/dataInput?intendedpath=%2FuserLand%2Fmilestone%3Fid%3D4",
		);
		expect(mocks.showAlert).toHaveBeenCalledWith(
			"Incomplete",
			"Please answer",
			false,
			false,
			null,
			null,
			{ priority: 1 },
		);

		// Concurrent failures while navigating do not redirect again.
		handler(error);
		expect(mocks.goto).toHaveBeenCalledOnce();

		navigation.resolve();
		await vi.waitFor(() => {
			handler(error);
			expect(mocks.goto).toHaveBeenCalledTimes(2);
		});
	});

	it("ignores other errors", () => {
		const handler = installAndGetHandler();

		handler({ detail: "Forbidden" });
		handler("Internal Server Error");

		expect(mocks.goto).not.toHaveBeenCalled();
		expect(mocks.showAlert).not.toHaveBeenCalled();
	});

	it("does nothing on the data form itself", () => {
		window.history.replaceState({}, "", "/userLand/dataInput");
		const handler = installAndGetHandler();

		handler({ detail: "USER_DATA_INCOMPLETE" });

		expect(mocks.goto).not.toHaveBeenCalled();
	});

	it("removes the interceptor during layout cleanup", () => {
		installUserDataIncompleteHandler()();

		expect(mocks.eject).toHaveBeenCalledWith(mocks.errorUse.mock.calls[0][0]);
	});
});
