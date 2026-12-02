<script lang="ts">
import { Button, Input, Label, Modal, Select } from "flowbite-svelte";
import {
	type ChildSharingPublic,
	getChildSharing,
	inviteChildObserver,
	respondToChildInvitation,
	revokeChildObserver,
} from "#lib/client/index.ts";
import { i18n } from "#lib/i18n.svelte.ts";
import { translationIds } from "#lib/translations.ts";

let { childId, open = $bindable(false) }: { childId: number; open: boolean } =
	$props();
const tr = $derived({
	...translationIds.childSharing,
	...i18n.tr.childSharing,
});
let sharing = $state<ChildSharingPublic>();
let email = $state("");
let kind = $state<"shared" | "independent">("shared");
let busy = $state(false);
let error = $state("");

async function loadSharing() {
	const result = await getChildSharing({ path: { child_id: childId } });
	sharing = result.data;
}

$effect(() => {
	if (open) {
		error = "";
		void loadSharing();
	}
});

// Sends a sharing request, then reloads the sharing details or shows the error.
// Returns whether it succeeded: false if another request was still running.
async function send(
	action: () => Promise<{ error?: unknown; response?: Response }>,
	conflictError = tr.error,
): Promise<boolean> {
	if (busy) return false;
	busy = true;
	error = "";
	try {
		const result = await action();
		if (!result.error) {
			await loadSharing();
			return true;
		}
		const status = result.response?.status;
		if (status === 429) error = tr.tooManyRequests;
		else if (status === 409) error = conflictError;
		else error = tr.error;
	} catch {
		error = tr.error;
	} finally {
		busy = false;
	}
	return false;
}

async function invite() {
	const sent = await send(
		() =>
			inviteChildObserver({
				path: { child_id: childId },
				body: { email: email.trim(), kind },
			}),
		tr.invitationConflict,
	);
	if (sent) email = "";
}

function revoke(observerId: number) {
	return send(() =>
		revokeChildObserver({
			path: { child_id: childId, observer_id: observerId },
		}),
	);
}

function cancelInvitation(invitationId: number) {
	return send(() =>
		respondToChildInvitation({
			path: { invitation_id: invitationId },
			body: { action: "cancel" },
		}),
	);
}
</script>

<Modal bind:open size="md" title={tr.title}>
    {#if error}<p role="alert" class="mb-3 text-red-700 dark:text-red-400">{error}</p>{/if}
    {#if sharing?.is_owner}
        <form class="space-y-3" onsubmit={(event) => {
            event.preventDefault();
            void invite();
        }}>
            <h4 class="font-medium">{tr.inviteObserver}</h4>
            <Label for="observer-email">{tr.email}</Label>
            <Input id="observer-email" type="email" bind:value={email} required />
            <Label for="observation-type">{tr.observationType}</Label>
            <Select id="observation-type" bind:value={kind} items={[
                {value: "shared", name: tr.shared}, {value: "independent", name: tr.independent},
            ]} />
            <p class="text-sm text-gray-600 dark:text-gray-300">{kind === "shared" ? tr.sharedDetails : tr.independentDetails}</p>
            <p class="text-sm text-gray-600 dark:text-gray-300">{tr.invitationHint}</p>
            <Button type="submit" disabled={busy}>{tr.sendInvitation}</Button>
        </form>
        {#if sharing.observers.length}
            <h4 class="mt-5 font-medium">{tr.acceptedObservers}</h4>
            <ul class="divide-y divide-gray-200 dark:divide-gray-700">
                {#each sharing.observers as observer (observer.user_id)}
                    <li class="flex flex-wrap items-center justify-between gap-2 py-2">
                        <span class="break-all">{observer.email}</span>
                        <Button size="sm" color="light" type="button" disabled={busy} onclick={() => revoke(observer.user_id)}>{tr.revoke}</Button>
                    </li>
                {/each}
            </ul>
        {/if}
        {#if sharing.invitations.length}
            <h4 class="mt-5 font-medium">{tr.pendingInvitations}</h4>
            <ul class="divide-y divide-gray-200 dark:divide-gray-700">
                {#each sharing.invitations as invitation (invitation.id)}
                    <li class="flex flex-wrap items-center justify-between gap-2 py-2">
                        <span><span class="break-all">{invitation.email}</span> · {tr[invitation.kind]}</span>
                        <Button size="sm" color="light" type="button" disabled={busy} onclick={() => cancelInvitation(invitation.id)}>{tr.cancelInvitation}</Button>
                    </li>
                {/each}
            </ul>
        {/if}
    {:else if sharing}
        <p>{sharing.owner_email ? tr.sharedBy.replace("{email}", sharing.owner_email) : tr.sharedWithYou}</p>
    {/if}
</Modal>
