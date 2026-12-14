import { goto } from "$app/navigation";
import { navigating, page } from "$app/state";
import type { ChildPublic, MilestoneGroupPublic } from "#lib/client/index.ts";
import { childrenPath } from "#lib/userData.ts";

export function positiveId(value: string | null): number | null {
	const id = Number(value);
	return Number.isSafeInteger(id) && id > 0 && String(id) === value ? id : null;
}

// Keep focus and scroll position when switching views within a page.
export function updateView(
	changes: Record<string, string | number | null>,
	replace = false,
) {
	// Merge rapid filter changes even while the previous navigation is pending.
	const target = navigating.to?.url;
	const current = target?.pathname === page.url.pathname ? target : page.url;
	const url = new URL(current.href);
	for (const [key, value] of Object.entries(changes)) {
		if (value === null) url.searchParams.delete(key);
		else url.searchParams.set(key, String(value));
	}
	if (url.href !== current.href) return goto(url, { replace, reset: false });
}

export const newChildPath = `${childrenPath}/new`;

export function childPath(id: number) {
	return `${childrenPath}/${id}`;
}

export function feedbackPath(id: number) {
	return `${childPath(id)}/feedback`;
}

export type ObservationMode = "continuous" | "round";

export type MilestonePageData = {
	child: ChildPublic;
	mode: ObservationMode;
	groups: MilestoneGroupPublic[];
};

export function milestonePath(
	childId: number,
	mode: ObservationMode,
	selection?: { group: number; milestone?: number; incomplete?: boolean },
) {
	const path = `${childPath(childId)}/milestone`;
	const params = new URLSearchParams({ mode });
	if (!selection) return `${path}/group?${params}`;
	params.set("group", String(selection.group));
	if (selection.milestone !== undefined)
		params.set("milestone", String(selection.milestone));
	if (selection.incomplete) params.set("incomplete", "1");
	return `${path}${selection.milestone === undefined ? "/overview" : ""}?${params}`;
}

// Resolve stable IDs against the groups available to this child and observation mode.
export function milestoneView({ child, mode, groups }: MilestonePageData) {
	const params = page.url.searchParams;
	const groupId = positiveId(params.get("group"));
	const group = groups.find((item) => item.id === groupId);
	const incompleteOnly = params.get("incomplete") === "1";
	const groupsPath = milestonePath(child.id, mode);
	const overviewPath = group
		? milestonePath(child.id, mode, {
				group: group.id,
				incomplete: incompleteOnly,
			})
		: groupsPath;
	return { group, incompleteOnly, groupsPath, overviewPath };
}

export function setIncompleteOnly(value: boolean) {
	return updateView({ incomplete: value ? 1 : null }, true);
}
