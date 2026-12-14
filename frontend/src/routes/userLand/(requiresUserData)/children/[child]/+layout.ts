import { error, redirect } from "@sveltejs/kit";
import { loginPath } from "#lib/auth/paths.ts";
import { getChild } from "#lib/client/sdk.gen.ts";
import { i18n } from "#lib/i18n.svelte.ts";
import { positiveId } from "#lib/navigation.ts";
import { childrenPath } from "#lib/userData.ts";
import type { LayoutLoad } from "./$types";

// Child ids are only known at runtime, and the pages need the signed-in user:
// render them in the browser only (served by the SPA fallback page).
export const prerender = false;
export const ssr = false;

// Runs alongside the parent's user data check, which takes precedence.
export const load: LayoutLoad = async ({ params, url, fetch, untrack }) => {
	const childId = positiveId(params.child);
	if (!childId) redirect(307, childrenPath);
	const child = await getChild({ fetch, path: { child_id: childId } });
	if (child.response?.status === 401) {
		redirect(307, loginPath(untrack(() => `${url.pathname}${url.search}`)));
	}
	if (child.response?.status === 404) redirect(307, childrenPath);
	if (!child.data) error(503, i18n.tr.childData.alertMessageRetrieving);
	return { child: child.data };
};
