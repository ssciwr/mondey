import { error, redirect } from "@sveltejs/kit";
import {
	getContinuousMilestoneGroups,
	getMilestoneGroups,
} from "#lib/client/index.ts";
import { i18n } from "#lib/i18n.svelte.ts";
import { type ObservationMode, childPath } from "#lib/navigation.ts";
import type { LayoutLoad } from "./$types";

// Load the available groups once per child and mode, including on a deep link.
// The round endpoint can start a round, so never default to it.
export const load: LayoutLoad = async ({ parent, url, fetch }) => {
	const { child } = await parent();
	const modes: ObservationMode[] = ["continuous", "round"];
	const mode = modes.find((item) => item === url.searchParams.get("mode"));
	if (!mode) redirect(307, childPath(child.id));
	const options = { fetch, path: { child_id: child.id } };
	const { data } =
		mode === "continuous"
			? await getContinuousMilestoneGroups(options)
			: await getMilestoneGroups(options);
	if (!data) error(503, i18n.tr.milestone.alertMessageRetrieving);
	return { mode, groups: data };
};
