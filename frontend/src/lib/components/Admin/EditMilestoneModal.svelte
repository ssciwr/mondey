<svelte:options runes={true}/>

<script lang="ts">
import { Button, Input, Label, Modal, Select } from "flowbite-svelte";
import {
	createMilestone,
	deleteMilestoneImage,
	updateMilestone,
	uploadMilestoneImage,
} from "#lib/client/sdk.gen.ts";
import type { MilestoneAdmin, MilestoneText } from "#lib/client/types.gen.ts";
import CancelButton from "#lib/components/Admin/CancelButton.svelte";
import EditImage from "#lib/components/Admin/EditImage.svelte";
import InputAutoTranslate from "#lib/components/Admin/InputAutoTranslate.svelte";
import MilestoneExpectedAgeModal from "#lib/components/Admin/MilestoneExpectedAgeModal.svelte";
import SaveButton from "#lib/components/Admin/SaveButton.svelte";
import ImageFileUpload from "#lib/components/DataInput/ImageFileUpload.svelte";
import DeleteModal from "#lib/components/DeleteModal.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { milestoneGroups } from "#lib/stores/adminStore.svelte.ts";

let {
	open = $bindable(false),
	milestone = $bindable(null),
	// called after saving when the milestone was moved to a different group, so the parent
	// can offer to recalculate statistics (this modal is torn down on save, so it cannot own
	// the recalculation modal itself)
	onGroupChanged = undefined,
}: {
	open: boolean;
	milestone: MilestoneAdmin | null;
	onGroupChanged?: () => void;
} = $props();
let files: FileList | undefined = $state(undefined);
let images: Array<string> = $state([]);
let currentMilestoneImageId: number | null = $state(null as number | null);
let showDeleteMilestoneImageModal: boolean = $state(false);
let showMilestoneExpectedAgeModal: boolean = $state(false);

// Keep the original group to detect moves when saving the draft.
let initialGroupId: number | null = null;
let selectedGroupId: number | null = $state(null);
let wasOpen = false;
$effect(() => {
	if (open && !wasOpen && milestone) {
		initialGroupId = milestone.group_id;
		selectedGroupId = milestone.group_id;
	}
	wasOpen = open;
});

const groupItems = $derived(
	milestoneGroups.data.map((group) => ({
		value: group.id,
		name: group.text[i18n.locale]?.title || group.text.de?.title || "",
	})),
);

const textKeys = ["title", "desc", "obs", "help", "importance"] as Array<
	keyof typeof i18n.tr.admin & keyof MilestoneText
>;

async function saveChanges(): Promise<boolean> {
	if (!milestone || selectedGroupId === null) {
		return false;
	}
	const groupChanged = milestone.id !== 0 && selectedGroupId !== initialGroupId;
	const body = { ...milestone, group_id: selectedGroupId };
	const { data } = milestone.id
		? await updateMilestone({ body })
		: await createMilestone({
				path: { milestone_group_id: selectedGroupId },
				body,
			});
	if (!data) {
		return false;
	}
	Object.assign(milestone, data);

	// The milestone update is already committed. Synchronize the store and report a move before
	// attempting image uploads, whose failure must not hide the persisted group change.
	initialGroupId = selectedGroupId;
	await milestoneGroups.refresh();
	if (groupChanged) {
		onGroupChanged?.();
	}

	if (files && files.length > 0) {
		for (const file of files) {
			const { error: uploadError } = await uploadMilestoneImage({
				body: { file: file },
				path: { milestone_id: milestone.id },
			});
			if (uploadError) {
				console.log(uploadError);
				return false;
			}
		}
		await milestoneGroups.refresh();
	}
	return true;
}

async function deleteMilestoneImageAndUpdate() {
	if (!milestone || !currentMilestoneImageId) {
		return;
	}
	const { data, error } = await deleteMilestoneImage({
		path: { milestone_image_id: currentMilestoneImageId },
	});
	if (error) {
		console.log(error);
	} else {
		milestone.images = milestone.images.filter(
			(e) => e.id !== currentMilestoneImageId,
		);
		await milestoneGroups.refresh();
	}
}
let saveFailed = $state(false);
</script>

<Modal title={`${i18n.tr.admin.milestone} – ${milestone?.id ? i18n.tr.admin.edit : i18n.tr.admin.add}`} bind:open size="xl">
    {#if milestone}
        <div>
            <Label class="mb-2">{i18n.tr.admin.name}</Label>
            <Input bind:value={milestone.name} placeholder={i18n.tr.admin.name}/>
        </div>
        <div>
            <Label class="mb-2">{i18n.tr.admin.milestoneGroup}</Label>
            <Select
				data-testid="milestoneGroupSelect"
				class="mt-2"
				items={groupItems}
				bind:value={selectedGroupId}
				placeholder=""
            />
        </div>
        {#each textKeys as textKey}
            {@const title = i18n.tr.admin[textKey]}
            <div>
                <Label class="mb-2">{title}</Label>
                {#each i18n.locales as lang_id}
                    <div class="mb-1">
                        <InputAutoTranslate bind:value={milestone.text[lang_id][textKey]}
                                            locale={lang_id} de_text={milestone.text["de"][textKey]}
                                            placeholder={title} multiline={["obs", "help", "importance"].indexOf(textKey) !== -1} />
                    </div>
                {/each}
            </div>
        {/each}
        <div>
            <Label>{i18n.tr.admin.expectedAge}</Label>
            <div class="flex-row mt-2">
                {`${milestone.expected_age_months}m (${i18n.tr.admin.minRelevantAge} ${milestone.relevant_age_min}m, ${i18n.tr.admin.maxRelevantAge} ${milestone.relevant_age_max}m)`}
                <Button class="mx-4" onclick={() => {showMilestoneExpectedAgeModal = true;}}>{i18n.tr.admin.edit}</Button>
            </div>
        </div>
        <div>
            <Label for="img_upload" class="pb-2">{i18n.tr.admin.images}</Label>
            <div class="flex flex-row">
                {#each milestone.images as milestoneImage (milestoneImage.id)}
                    <EditImage
                            filename={`m/${milestoneImage.id}.webp`}
                            ondelete={() => {
						currentMilestoneImageId = milestoneImage.id ?? null;
						showDeleteMilestoneImageModal = true;
				}}
                    />
                {/each}
                {#each images as image}
                    <img src={image} width="96" height="96" alt="milestone" class="w-24 h-24 m-2"/>
                {/each}
            </div>
            <ImageFileUpload bind:files bind:images multiple></ImageFileUpload>
        </div>
    {/if}
    {#snippet footer()}
		{#if saveFailed}<p role="alert" class="text-red-800 dark:text-red-300">{i18n.tr.admin.unableToSave}</p>{/if}
		<SaveButton onclick={async () => {
			saveFailed = !(await saveChanges());
			if (!saveFailed) {
				open = false;
			}
		}}/>
        <CancelButton onclick={() => {open = false;}}/>
    {/snippet}
</Modal>

<DeleteModal bind:open={showDeleteMilestoneImageModal} onclick={deleteMilestoneImageAndUpdate}></DeleteModal>

{#key showMilestoneExpectedAgeModal}
    {#if milestone}
        <MilestoneExpectedAgeModal bind:open={showMilestoneExpectedAgeModal} bind:milestone={milestone} />
    {/if}
{/key}
