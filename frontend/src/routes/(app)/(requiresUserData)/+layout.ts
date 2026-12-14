import { browser } from "$app/env";
import { error, redirect } from "@sveltejs/kit";
import { loginPath } from "#lib/auth/paths.ts";
import { getUserDataComplete } from "#lib/client/sdk.gen.ts";
import { i18n } from "#lib/i18n.svelte.ts";
import { userDataCompletionPath } from "#lib/userData.ts";
import type { LayoutLoad } from "./$types";

// Child and milestone pages need the user's required profile answers first.
// The URL is untracked so this only runs when entering these pages, not on
// every navigation between them; if the required questions change meanwhile,
// the backend's USER_DATA_INCOMPLETE error handler redirects instead.
export const load: LayoutLoad = async ({ url, fetch, untrack }) => {
	if (!browser) {
		return;
	}
	const intendedPath = untrack(() => `${url.pathname}${url.search}`);
	const { data, response } = await getUserDataComplete({
		fetch,
		cache: "no-store",
	});
	if (response?.status === 401) {
		redirect(307, loginPath(intendedPath));
	}
	if (typeof data !== "boolean") {
		error(503, i18n.tr.userData.alertMessageError);
	}
	if (!data) {
		redirect(307, userDataCompletionPath(intendedPath));
	}
};
