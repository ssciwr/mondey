import { goto } from "$app/navigation";

import { currentPath } from "#lib/auth/paths.ts";
import { client } from "#lib/client/client.gen.ts";
import { i18n } from "#lib/i18n.svelte.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { userDataCompletionPath, userDataPath } from "#lib/userData.ts";

let redirecting = false;

function isUserDataIncomplete(error: unknown): boolean {
	return (
		typeof error === "object" &&
		error !== null &&
		"detail" in error &&
		error.detail === "USER_DATA_INCOMPLETE"
	);
}

// The backend refuses child and milestone requests while required profile
// questions are unanswered, for example after an admin adds a new one. Send the
// user to the profile form and back to this page once it is complete.
function handleUserDataIncomplete(error: unknown): unknown {
	if (
		!isUserDataIncomplete(error) ||
		redirecting ||
		window.location.pathname === userDataPath
	) {
		return error;
	}
	redirecting = true;
	// Shown with priority so the caller's generic error alert does not replace it.
	alertStore.showAlert(
		i18n.tr.userData.incompleteTitle,
		i18n.tr.userData.incompleteMessage,
		false,
		false,
		null,
		null,
		{ priority: 1 },
	);
	void goto(userDataCompletionPath(currentPath())).finally(() => {
		redirecting = false;
	});
	return error;
}

export function installUserDataIncompleteHandler(): () => void {
	client.interceptors.error.use(handleUserDataIncomplete);
	return () => {
		client.interceptors.error.eject(handleUserDataIncomplete);
	};
}
