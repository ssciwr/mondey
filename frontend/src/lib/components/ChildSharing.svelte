<script lang="ts">
import { goto } from "$app/navigation";
import { Button, Input, Label, Select } from "flowbite-svelte";
import { onMount } from "svelte";
import {
	type ChildSharingPublic,
	deleteChild,
	getChildSharing,
	inviteChildObserver,
	respondToChildInvitation,
	revokeChildObserver,
} from "#lib/client/index.ts";
import DangerousDeleteModal from "#lib/components/DangerousDeleteModal.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { currentChild } from "#lib/stores/childrenStore.svelte.ts";
import { translationIds } from "#lib/translations.ts";

let { childId }: { childId: number } = $props();
const tr = $derived({
	...translationIds.childSharing,
	...i18n.tr.childSharing,
});
let sharing = $state<ChildSharingPublic>();
let email = $state("");
let kind = $state<"shared" | "independent">("shared");
let busy = $state(false);
let error = $state("");
let showDelete = $state(false);

async function loadSharing() {
	const result = await getChildSharing({ path: { child_id: childId } });
	sharing = result.data;
}

onMount(() => {
	void loadSharing();
});

function leaveDeletedChild() {
	currentChild.id = null;
	void goto("/userLand/children");
}

// Sends a sharing request and shows any error. Returns the response, or
// undefined if the request failed or another one was still running.
async function send<T>(
	action: () => Promise<{ data?: T; error?: unknown; response?: Response }>,
	conflictError = tr.error,
): Promise<{ data?: T } | undefined> {
	if (busy) return;
	busy = true;
	error = "";
	try {
		const result = await action();
		if (!result.error) return result;
		const status = result.response?.status;
		if (status === 429) error = tr.tooManyRequests;
		else if (status === 409) error = conflictError;
		else error = tr.error;
	} catch {
		error = tr.error;
	} finally {
		busy = false;
	}
}

async function invite() {
	const result = await send(
		() =>
			inviteChildObserver({
				path: { child_id: childId },
				body: { email: email.trim(), kind },
			}),
		tr.invitationConflict,
	);
	if (!result) return;
	email = "";
	await loadSharing();
}

async function revoke(observerId: number) {
	const result = await send(() =>
		revokeChildObserver({
			path: { child_id: childId, observer_id: observerId },
		}),
	);
	// Revoking the last observer who had not approved a pending deletion deletes the child
	if (result?.data?.child_deleted) leaveDeletedChild();
	else if (result) await loadSharing();
}

async function cancelInvitation(invitationId: number) {
	const result = await send(() =>
		respondToChildInvitation({
			path: { invitation_id: invitationId },
			body: { action: "cancel" },
		}),
	);
	if (result) await loadSharing();
}
</script>

{#if sharing}
    <section class="container m-1 mt-6 mx-auto max-w-xl rounded-lg border border-gray-200 p-4 dark:border-gray-700">
        <h3 class="mb-3 text-lg font-semibold">{tr.title}</h3>
        {#if error}<p role="alert" class="mb-3 text-red-700 dark:text-red-400">{error}</p>{/if}
        {#if sharing.deletion_pending}
            <p role="status" class="mb-3">{tr.deletionPending}</p>
        {/if}
        {#if sharing.is_owner}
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
            <Button class="mt-6" color="red" type="button" disabled={busy} onclick={() => { showDelete = true; }}>{i18n.tr.admin.delete}</Button>
            <DangerousDeleteModal
                bind:open={showDelete}
                intendedConfirmCode={i18n.tr.admin.delete}
                deleteDryRunnableRequest={(dryRun) => deleteChild({path: {child_id: childId}, query: {dry_run: dryRun}})}
                afterDelete={(result) => {
                    if (result.pending_approval) {
                        void loadSharing();
                    } else {
                        leaveDeletedChild();
                    }
                }}
            />
        {:else}
            <p>{tr.sharedWithYou}</p>
        {/if}
    </section>
{/if}
