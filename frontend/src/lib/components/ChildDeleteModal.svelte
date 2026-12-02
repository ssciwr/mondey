<svelte:options runes={true} />

<script lang="ts">
import { goto } from "$app/navigation";
import { Button, Input, Label, Modal, Select, Spinner } from "flowbite-svelte";
import ExclamationCircleOutline from "flowbite-svelte-icons/ExclamationCircleOutline.svelte";
import { buttonClasses } from "#lib/buttonClasses.ts";
import {
	type ChildSharingPublic,
	deleteChild,
	getChildSharing,
} from "#lib/client/index.ts";
import { i18n } from "#lib/i18n.svelte.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { currentChild } from "#lib/stores/childrenStore.svelte.ts";
import { translationIds } from "#lib/translations.ts";

let { childId, open = $bindable(false) }: { childId: number; open: boolean } =
	$props();
const tr = $derived({
	...translationIds.childSharing,
	...i18n.tr.childSharing,
});
const childText = $derived({
	...translationIds.childData,
	...i18n.tr.childData,
});
let sharing = $state<ChildSharingPublic>();
let deleting = $state(false);
// the user types this word to confirm the deletion
let confirmCode = $state("");
let confirmed = $derived(
	confirmCode.trim() === childText.deleteChildConfirmCode,
);
// the observer who inherits a shared child when its owner deletes it
// (the dropdown's placeholder binds an empty string)
let inheritorId = $state<number | "">();
let inheritor = $derived(
	sharing?.observers.find((observer) => observer.user_id === inheritorId),
);
// the owner of a shared child must choose an inheritor before deleting it
let needsInheritor = $derived(
	Boolean(sharing?.is_owner && sharing.observers.length),
);
// what deleting the child means for the user
let notice = $derived(
	!sharing
		? undefined
		: !sharing.is_owner
			? tr.leaveNotice
			: inheritor
				? tr.transferNotice.replace("{email}", inheritor.email)
				: needsInheritor
					? tr.inheritorHint
					: childText.deleteChildRetentionNotice,
);

$effect(() => {
	if (!open) {
		sharing = undefined;
		inheritorId = undefined;
		confirmCode = "";
		deleting = false;
		return;
	}
	let cancelled = false;
	void getChildSharing({ path: { child_id: childId } }).then((result) => {
		if (!cancelled) sharing = result.data;
	});
	return () => {
		cancelled = true;
	};
});

async function removeChild() {
	deleting = true;
	const result = await deleteChild({
		path: { child_id: childId },
		query: {
			dry_run: false,
			inheritor_id: inheritor?.user_id,
		},
	});
	deleting = false;
	if (result.error) {
		alertStore.showAlert(
			childText.alertMessageTitle,
			childText.deleteChildError,
			true,
			false,
		);
		console.error(result.error);
		return;
	}
	open = false;
	currentChild.id = null;
	void goto("/userLand/children");
}
</script>

<Modal bind:open size="xs" outsideclose={false}>
    <div class="text-center">
        <ExclamationCircleOutline class="mx-auto mb-4 h-12 w-12 text-gray-400 dark:text-gray-200"/>
        <h3 class="mb-5 text-lg font-normal text-gray-500 dark:text-gray-400">
            {childText.deleteChildAreYouSure}
        </h3>

        {#if !sharing}
            <div class="mb-6">
                <Spinner/>
            </div>
        {:else}
            {#if needsInheritor}
                <div class="mb-5 text-left">
                    <Label for="inheritor">{tr.inheritor}</Label>
                    <Select id="inheritor" bind:value={inheritorId} placeholder={tr.chooseInheritor} items={
                        sharing.observers.map((observer) => ({value: observer.user_id, name: observer.email}))
                    } />
                </div>
            {/if}
            <p class="mb-6">{notice}</p>

            <div class="mb-5 text-left">
                <Label for="confirm-child-delete">
                    {childText.deleteChildEnterConfirmCode.replace("{code}", childText.deleteChildConfirmCode)}
                </Label>
                <Input id="confirm-child-delete" bind:value={confirmCode} autocomplete="off" />
            </div>

            <Button color="red" class="me-2" disabled={deleting || !confirmed || (needsInheritor && !inheritor)}
                    onclick={removeChild}>
                {#if deleting}
                    <Spinner class="me-2" size="4"/>
                {/if}
                {childText.deleteChildConfirm}
            </Button>
        {/if}

        <Button class={buttonClasses.secondary} onclick={() => { open = false; }}>{childText.deleteChildCancel}</Button>
    </div>
</Modal>
