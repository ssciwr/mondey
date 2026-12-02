<svelte:options runes={true}/>

<script lang="ts">
import { Button, Input, Label, Modal, Select, Spinner } from "flowbite-svelte";
import ExclamationCircleOutline from "flowbite-svelte-icons/ExclamationCircleOutline.svelte";
import { buttonClasses } from "#lib/buttonClasses.ts";
import {
	type DeleteResponse,
	type OwnedSharedChild,
	getOwnedSharedChildren,
} from "#lib/client/index.ts";
import { i18n } from "#lib/i18n.svelte.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";

type DeleteRequestResult = {
	data?: unknown;
	error?: unknown;
};

let {
	open = $bindable(false),
	deleteRequest,
	afterDelete,
}: {
	open: boolean;
	deleteRequest: (
		dryRun: boolean,
		password: string,
		inheritors: Record<string, number>,
	) => Promise<DeleteRequestResult> | undefined;
	afterDelete: () => void;
} = $props();

let deletionWillAffectTotals = $state<DeleteResponse["children"]>({});
let password: string = $state("");
let deletionInProgress: boolean = $state(false);
// the children the user shares, each of which needs an observer to inherit it
let sharedChildren = $state<OwnedSharedChild[]>([]);
// the dropdowns' placeholder binds an empty string until an observer is chosen
let inheritors = $state<Record<string, number | "" | undefined>>({});
let allInheritorsChosen = $derived(
	sharedChildren.every((child) => typeof inheritors[child.id] === "number"),
);

async function loadSharedChildren() {
	const resp = await getOwnedSharedChildren();
	if (resp.error) {
		throw resp.error;
	}
	sharedChildren = resp.data ?? [];
}

let settingsText = $derived(i18n.tr.settings as Record<string, string>);

let sendDeleteRequest = async () => {
	if (password === "" || !allInheritorsChosen) {
		return;
	}
	deletionInProgress = true;
	const resp = await deleteRequest(
		false,
		password,
		Object.fromEntries(
			sharedChildren.map((child) => [child.id, inheritors[child.id] as number]),
		),
	);
	const data = (resp?.data ?? {}) as Partial<DeleteResponse>;

	if (resp && !resp.error && data.ok && data.dry_run === false) {
		open = false;
		afterDelete();
	} else {
		alertStore.showAlert(
			i18n.tr.settings.alertTitle,
			i18n.tr.settings.deleteAccountError,
			true,
			false,
		);
		console.error(resp?.error);
		// someone may have joined or left a shared child in the meantime
		await loadSharedChildren().catch(console.error);
	}
	deletionInProgress = false;
};

$effect(() => {
	if (!open) {
		deletionWillAffectTotals = {};
		sharedChildren = [];
		inheritors = {};
		password = "";
		deletionInProgress = false;
		return;
	}
	let cancelled = false;
	void (async () => {
		// a dry run first, so that the user is told what they are about to lose
		const [resp, sharedChildrenLoaded] = await Promise.all([
			deleteRequest(true, "", {}),
			loadSharedChildren().then(
				() => true,
				() => false,
			),
		]);
		if (cancelled) {
			return;
		}
		if (!resp || resp.error || !sharedChildrenLoaded) {
			alertStore.showAlert(
				i18n.tr.settings.alertTitle,
				i18n.tr.settings.deleteAccountError,
				true,
				false,
			);
			return;
		}
		const { children } = (resp.data ?? {}) as Partial<DeleteResponse>;
		if (children) {
			deletionWillAffectTotals = children;
		}
	})();
	return () => {
		cancelled = true;
	};
});
</script>

<Modal bind:open size="xs" id="deleteAccountModal" outsideclose={false}>
    <div class="text-center">
        <ExclamationCircleOutline class="mx-auto mb-4 h-12 w-12 text-gray-400 dark:text-gray-200"/>
        <h3 class="mb-5 text-lg font-normal text-gray-500 dark:text-gray-400">
            {i18n.tr.settings.deleteAccountAreYouSure}
        </h3>

        {#if Object.keys(deletionWillAffectTotals).length === 0}
            <div class="mb-6">
                <Spinner/>
            </div>
        {:else}
            {i18n.tr.settings.deleteAccountWillAffect}
            <div class="text-black bg-[rgb(255,220,220)] border-2 border-[darkred] rounded-[10px] p-2.5">
                <ul>
                    {#each Object.entries(deletionWillAffectTotals) as [translationKey, total]}
                        <li>{total} {settingsText?.[translationKey] ?? translationKey}</li>
                    {/each}
                </ul>
            </div>

            {#if sharedChildren.length}
                <div class="mt-5 text-left">
                    <p class="mb-3">{i18n.tr.settings.deleteAccountInheritors}</p>
                    {#each sharedChildren as child (child.id)}
                        <Label for="inheritor-{child.id}" class="mt-3 font-semibold">{child.name}</Label>
                        <Select
                                id="inheritor-{child.id}"
                                bind:value={inheritors[child.id]}
                                placeholder={i18n.tr.childSharing.chooseInheritor}
                                items={child.observers.map((observer) => ({value: observer.user_id, name: observer.email}))}
                        />
                    {/each}
                </div>
            {/if}

            <p class="mt-5">{i18n.tr.settings.deleteAccountIrreversible}</p>

            <div class="mt-6 mb-5">
                <Label
                        for="deleteAccountPassword"
                        class="font-semibold text-gray-700 dark:text-gray-400"
                >{i18n.tr.settings.deleteAccountEnterPassword}</Label>

                <Input
                        id="deleteAccountPassword"
                        bind:value={password}
                        type="password"
                        autocomplete="current-password"
                        placeholder={i18n.tr.settings.placeholder}
                />
            </div>

            <Button color="red" class="me-2" disabled={password === "" || !allInheritorsChosen || deletionInProgress}
                    onclick={sendDeleteRequest}>
                {#if deletionInProgress}
                    <Spinner class="me-2" size="4"/>
                {/if}
                {i18n.tr.settings.deleteAccountConfirm}
            </Button>
        {/if}

        <Button class={buttonClasses.secondary} onclick={() => {open = false;}}
        >{i18n.tr.settings.deleteAccountCancel}</Button>
    </div>
</Modal>
