<script lang="ts">
import { Button, Modal } from "flowbite-svelte";
import { onMount } from "svelte";
import {
	type ChildSharingInbox,
	type PendingChildDeletion,
	approveChildDeletionRequest,
	getChildSharingInbox,
	respondToChildInvitation,
} from "#lib/client/index.ts";
import { i18n } from "#lib/i18n.svelte.ts";
import { translationIds } from "#lib/translations.ts";

let { onChildrenChanged }: { onChildrenChanged: () => void } = $props();
const tr = $derived({
	...translationIds.childSharing,
	...i18n.tr.childSharing,
});
let inbox = $state<ChildSharingInbox>();
let busy = $state(false);
let error = $state(false);
let selectedDeletion = $state<PendingChildDeletion>();
let showApproval = $state(false);

async function loadInbox() {
	const result = await getChildSharingInbox();
	inbox = result.data;
}

onMount(() => {
	void loadInbox();
});

async function respond(
	action: () => Promise<{ error?: unknown }>,
	childrenChanged = true,
) {
	if (busy) return;
	busy = true;
	error = false;
	try {
		const result = await action();
		error = Boolean(result.error);
		await loadInbox();
		if (childrenChanged) onChildrenChanged();
	} catch {
		error = true;
	} finally {
		busy = false;
	}
}

function respondToInvitation(
	invitationId: number,
	action: "accept" | "decline",
) {
	return respond(
		() =>
			respondToChildInvitation({
				path: { invitation_id: invitationId },
				body: { action },
			}),
		// declining leaves the children list unchanged
		action === "accept",
	);
}
</script>

{#if error || inbox?.invitations.length || inbox?.deletion_requests.length}
    <section class="mx-2 my-3 rounded-lg border border-gray-200 p-4 dark:border-gray-700">
        <h2 class="mb-2 text-lg font-semibold">{tr.inbox}</h2>
        {#if error}<p role="alert" class="mb-2 text-red-700 dark:text-red-400">{tr.error}</p>{/if}
        <ul class="divide-y divide-gray-200 dark:divide-gray-700">
            {#each inbox?.invitations ?? [] as invitation (invitation.id)}
                <li class="flex flex-wrap items-center justify-between gap-3 py-3">
                    <div>
                        <h3 class="font-medium">{invitation.child_name} · {tr[invitation.kind]}</h3>
                        <p>{tr.invitationBy.replace("{email}", invitation.sender_email)}</p>
                        <p class="text-sm text-gray-600 dark:text-gray-300">{invitation.kind === "shared" ? tr.sharedDetails : tr.independentDetails}</p>
                    </div>
                    <div class="flex gap-2">
                        <Button size="sm" type="button" disabled={busy} onclick={() => respondToInvitation(invitation.id, "accept")}>{tr.accept}</Button>
                        <Button size="sm" color="light" type="button" disabled={busy} onclick={() => respondToInvitation(invitation.id, "decline")}>{tr.decline}</Button>
                    </div>
                </li>
            {/each}
            {#each inbox?.deletion_requests ?? [] as request (request.id)}
                <li class="flex flex-wrap items-center justify-between gap-3 py-3">
                    <p>{tr.deletionRequested.replace("{child}", request.child_name)}</p>
                    <Button size="sm" color="red" type="button" disabled={busy} onclick={() => { selectedDeletion = request; showApproval = true; }}>{tr.approveDeletion}</Button>
                </li>
            {/each}
        </ul>
    </section>
{/if}

<Modal bind:open={showApproval} size="sm" title={tr.approveDeletion}>
    {#if selectedDeletion}
        {@const request = selectedDeletion}
        <p class="mb-4">{tr.confirmDeletion.replace("{child}", request.child_name)}</p>
        <Button color="red" type="button" disabled={busy} onclick={() => {
            showApproval = false;
            void respond(() => approveChildDeletionRequest({path: {request_id: request.id}}));
        }}>{tr.approveDeletion}</Button>
        <Button color="light" type="button" onclick={() => { showApproval = false; }}>{i18n.tr.admin.noCancel}</Button>
    {/if}
</Modal>
