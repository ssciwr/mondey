<svelte:options runes={true} />

<script lang="ts">
import { Label, Modal } from "flowbite-svelte";
import { onMount } from "svelte";
import {
	createMilestoneGroupAdmin,
	updateMilestoneGroupAdmin,
	uploadMilestoneGroupImage,
} from "#lib/client/sdk.gen.ts";
import type {
	MilestoneGroupAdmin,
	MilestoneGroupText,
} from "#lib/client/types.gen.ts";
import CancelButton from "#lib/components/Admin/CancelButton.svelte";
import InputAutoTranslate from "#lib/components/Admin/InputAutoTranslate.svelte";
import SaveButton from "#lib/components/Admin/SaveButton.svelte";
import ImageFileUpload from "#lib/components/DataInput/ImageFileUpload.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import {
	milestoneGroupImageUrl,
	milestoneGroups,
} from "#lib/stores/adminStore.svelte.ts";

let {
	open = $bindable(false),
	milestoneGroup,
}: { open: boolean; milestoneGroup: MilestoneGroupAdmin | null } = $props();
let files: FileList | undefined = $state(undefined);
let image: string = $state("");

const textKeys = ["title", "desc"] as Array<
	keyof typeof i18n.tr.admin & keyof MilestoneGroupText
>;

onMount(() => {
	if (milestoneGroup?.id) {
		image = milestoneGroupImageUrl(milestoneGroup.id);
	}
});

async function reloadImg(url: string) {
	await fetch(url, { cache: "reload", mode: "no-cors" });
	document.body.querySelectorAll(`img[src='${url}']`).forEach((img) => {
		(img as HTMLImageElement).src = url;
	});
}

export async function saveChanges() {
	if (!milestoneGroup) {
		return;
	}
	const persist = milestoneGroup.id
		? updateMilestoneGroupAdmin
		: createMilestoneGroupAdmin;
	const { data } = await persist({ body: milestoneGroup });
	if (!data) {
		saveFailed = true;
		return;
	}
	Object.assign(milestoneGroup, data);
	await milestoneGroups.refresh();
	if (files?.length) {
		const { error } = await uploadMilestoneGroupImage({
			body: { file: files[0] },
			path: { milestone_group_id: milestoneGroup.id },
		});
		if (error) {
			saveFailed = true;
			return;
		}
		await reloadImg(milestoneGroupImageUrl(milestoneGroup.id));
	}
	open = false;
}
let saveFailed = $state(false);
</script>

<Modal title={`${i18n.tr.admin.milestoneGroup} – ${milestoneGroup?.id ? i18n.tr.admin.edit : i18n.tr.admin.add}`} bind:open size="xl">
	{#if milestoneGroup}
		{#each textKeys as textKey}
			{@const title = i18n.tr.admin[textKey]}
			<div>
				<Label class="mb-2">{title}</Label>
				{#each i18n.locales as lang_id}
					<div class="mb-1">
						<InputAutoTranslate bind:value={milestoneGroup.text[lang_id][textKey]} locale={lang_id} de_text={milestoneGroup.text["de"][textKey]} placeholder={title} multiline={true} />
					</div>
				{/each}
			</div>
		{/each}
		<div>
			<Label for="img_upload" class="pb-2">{i18n.tr.admin.image}</Label>
			<div class="flex flex-row">
				{#if image}<img src={image} width="48" height="48" alt="" class="mx-2" />{/if}
				<ImageFileUpload
					bind:files
					bind:image
				/>
			</div>
		</div>
	{/if}
	{#snippet footer()}
		{#if saveFailed}<p role="alert" class="text-red-800 dark:text-red-300">{i18n.tr.admin.unableToSave}</p>{/if}
		<SaveButton onclick={saveChanges}/>
		<CancelButton onclick={() => {open = false;}}/>
	{/snippet}
</Modal>
