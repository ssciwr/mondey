<svelte:options runes={true} />

<script lang="ts">
import { page } from "$app/state";
import {
	Table,
	TableBody,
	TableBodyCell,
	TableBodyRow,
	TableHead,
	TableHeadCell,
} from "flowbite-svelte";
import ChevronDownOutline from "flowbite-svelte-icons/ChevronDownOutline.svelte";
import ChevronUpOutline from "flowbite-svelte-icons/ChevronUpOutline.svelte";
import ImageOutline from "flowbite-svelte-icons/ImageOutline.svelte";
import {
	deleteMilestone,
	deleteMilestoneGroupAdmin,
	orderMilestoneGroupsAdmin,
	orderMilestonesAdmin,
} from "#lib/client/sdk.gen.ts";
import type {
	MilestoneAdmin,
	MilestoneGroupAdmin,
} from "#lib/client/types.gen.ts";
import AddButton from "#lib/components/Admin/AddButton.svelte";
import DeleteButton from "#lib/components/Admin/DeleteButton.svelte";
import EditButton from "#lib/components/Admin/EditButton.svelte";
import EditMilestoneGroupModal from "#lib/components/Admin/EditMilestoneGroupModal.svelte";
import EditMilestoneModal from "#lib/components/Admin/EditMilestoneModal.svelte";
import OrderItemsModal from "#lib/components/Admin/OrderItemsModal.svelte";
import RecalculateStatsModal from "#lib/components/Admin/RecalculateStatsModal.svelte";
import ReorderButton from "#lib/components/Admin/ReorderButton.svelte";
import DangerousDeleteModal from "#lib/components/DangerousDeleteModal.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { positiveId, updateView } from "#lib/navigation.ts";
import {
	milestoneGroupImageUrl,
	milestoneGroups,
} from "#lib/stores/adminStore.svelte.ts";
import AlertMessage from "../AlertMessage.svelte";

let currentMilestoneGroup = $state(null as MilestoneGroupAdmin | null);
const groupParam = $derived(positiveId(page.url.searchParams.get("group")));
const openGroupId = $derived(
	milestoneGroups.data?.some((group) => group.id === groupParam)
		? groupParam
		: null,
);
let showEditMilestoneGroupModal = $state(false);
let showDeleteMilestoneGroupModal = $state(false);

let currentMilestone = $state(null as MilestoneAdmin | null);
let showEditMilestoneModal = $state(false);
let showDeleteMilestoneModal = $state(false);
let showRecalculateStatsModal = $state(false);

let currentOrderEndpoint = $state(orderMilestonesAdmin);
let currentOrderItems = $state([] as Array<{ id: number; text: string }>);
let showOrderItemsModal = $state(false);

function addMilestoneGroup() {
	currentMilestoneGroup = {
		id: 0,
		order: 0,
		milestones: [],
		text: Object.fromEntries(
			i18n.locales.map((lang_id) => [
				lang_id,
				{ lang_id, title: "", desc: "" },
			]),
		),
	};
	showEditMilestoneGroupModal = true;
}

function addMilestone(group_id: number) {
	currentMilestone = {
		id: 0,
		group_id,
		order: 0,
		images: [],
		name: "",
		expected_age_months: 12,
		relevant_age_min: 6,
		relevant_age_max: 18,
		text: Object.fromEntries(
			i18n.locales.map((lang_id) => [
				lang_id,
				{ lang_id, title: "", desc: "", obs: "", help: "", importance: "" },
			]),
		),
	};
	showEditMilestoneModal = true;
}
function toggleGroup(id: number) {
	void updateView({ group: openGroupId === id ? null : id }, true);
}
</script>

{#snippet thumbnail(src: string)}
	<div class="relative grid size-12 place-items-center rounded-md bg-gray-100 text-gray-500 dark:bg-gray-700 dark:text-gray-300">
		<ImageOutline aria-hidden="true" />
		<img {src} alt="" width="48" height="48"
			class="absolute inset-0 size-full rounded-md bg-gray-100 object-contain dark:bg-gray-700"
			onerror={(event) => { event.currentTarget.setAttribute("hidden", ""); }}
			onload={(event) => { event.currentTarget.removeAttribute("hidden"); }} />
	</div>
{/snippet}

{#if i18n.locale}
{#if milestoneGroups.data}
	<Table>
		<TableHead>
			<TableHeadCell colspan={4}>{i18n.tr.admin.milestoneGroups}</TableHeadCell>
		</TableHead>
		<TableBody>
			{#each milestoneGroups.data as milestoneGroup (milestoneGroup.id)}
				{@const groupTitle = milestoneGroup.text[i18n.locale]?.title}
				{@const expanded = openGroupId === milestoneGroup.id}
				<TableBodyRow
					onclick={() => toggleGroup(milestoneGroup.id)}
					class={expanded ? "cursor-pointer bg-primary-50 dark:bg-primary-900" : "cursor-pointer text-gray-800 dark:text-gray-100"}
				>
					<TableBodyCell class="px-2">
						<button type="button" class="grid size-11 cursor-pointer place-items-center rounded-lg text-primary-800 hover:bg-primary-100 dark:text-primary-200 dark:hover:bg-gray-700"
							aria-label={groupTitle || `${i18n.tr.admin.milestoneGroup} ${milestoneGroup.id}`}
							aria-expanded={expanded}
							onclick={(event) => {event.stopPropagation(); toggleGroup(milestoneGroup.id);}}>
							{#if expanded}<ChevronUpOutline />{:else}<ChevronDownOutline />{/if}
						</button>
					</TableBodyCell>
					<TableBodyCell class="px-2">
						{@render thumbnail(milestoneGroupImageUrl(milestoneGroup.id))}
					</TableBodyCell>
					<TableBodyCell class="min-w-32 whitespace-normal wrap-anywhere px-2 text-gray-900 dark:text-gray-100">
						{groupTitle}
					</TableBodyCell>
					<TableBodyCell>
						<EditButton
							onclick={(event: Event) => {
								event.stopPropagation();
								currentMilestoneGroup = $state.snapshot(milestoneGroup);
								showEditMilestoneGroupModal = true;
							}}
						/>
						<DeleteButton
							onclick={(event: Event) => {
								event.stopPropagation();
								currentMilestoneGroup = milestoneGroup;
								showDeleteMilestoneGroupModal = true;
							}}
						/>
					</TableBodyCell>
				</TableBodyRow>
				{#if expanded}
					<TableBodyRow class="bg-primary-50 dark:bg-primary-900">
						<TableBodyCell></TableBodyCell>
						<TableBodyCell colspan={3}>
							<Table>
								<TableHead>
									<TableHeadCell colspan={4}>{i18n.tr.admin.milestones}</TableHeadCell>
								</TableHead>
								<TableBody>
									{#each milestoneGroup.milestones as milestone (milestone.id)}
										{@const milestoneTitle = milestone?.text[i18n.locale]?.title}
										<TableBodyRow>
											<TableBodyCell>
												{#if milestone?.images?.length}
													{@render thumbnail(`${import.meta.env.VITE_MONDEY_API_URL}/static/m/${milestone.images[0].id}.webp`)}
												{/if}
											</TableBodyCell>
											<TableBodyCell class="min-w-40 whitespace-normal wrap-anywhere">{milestoneTitle}</TableBodyCell>
											<TableBodyCell>
												<EditButton
													dataTestid={`edit-milestone-${milestone.id}`}
													onclick={(event: Event) => {
														event.stopPropagation();
														currentMilestone = $state.snapshot(milestone);
														showEditMilestoneModal = true;
													}}
												/>
												<DeleteButton
													onclick={(event: Event) => {
														event.stopPropagation();
														currentMilestone = milestone;
														showDeleteMilestoneModal = true;
													}}
												/>
											</TableBodyCell>
										</TableBodyRow>
									{/each}
									<TableBodyRow>
										<TableBodyCell></TableBodyCell>
										<TableBodyCell></TableBodyCell>
										<TableBodyCell>
											<ReorderButton
													onclick={(event: Event) => {
														event.stopPropagation();
														currentOrderEndpoint = orderMilestonesAdmin;
														currentOrderItems = milestoneGroup.milestones.map((milestone) => {return {id: milestone.id, text: milestone?.text?.[i18n.locale]?.title ?? ''};});
														showOrderItemsModal = true;
													}} />
											<AddButton onclick={() => addMilestone(milestoneGroup.id)} />
										</TableBodyCell>
									</TableBodyRow>
								</TableBody>
							</Table>
						</TableBodyCell>
					</TableBodyRow>
				{/if}
			{/each}
			<TableBodyRow>
				<TableBodyCell></TableBodyCell>
				<TableBodyCell></TableBodyCell>
				<TableBodyCell></TableBodyCell>
				<TableBodyCell>
					<ReorderButton
							onclick={(event: Event) => {
								event.stopPropagation();
								currentOrderEndpoint = orderMilestoneGroupsAdmin;
								currentOrderItems = milestoneGroups.data.map((milestoneGroup) => {return {id: milestoneGroup.id, text: milestoneGroup?.text?.[i18n.locale]?.title ?? ''};});
								showOrderItemsModal = true;
							}} />
					<AddButton onclick={addMilestoneGroup} />
				</TableBodyCell>
			</TableBodyRow>
		</TableBody>
	</Table>
{/if}

{#key showEditMilestoneGroupModal}
	<EditMilestoneGroupModal
		bind:open={showEditMilestoneGroupModal}
		milestoneGroup={currentMilestoneGroup}
	></EditMilestoneGroupModal>
{/key}
<DangerousDeleteModal bind:open={showDeleteMilestoneGroupModal} itemName={currentMilestoneGroup?.text[i18n.locale]?.title || currentMilestoneGroup?.text.de?.title || `#${currentMilestoneGroup?.id}`} intendedConfirmCode={i18n.tr.admin.milestones}
  deleteDryRunnableRequest={(dry_run) => currentMilestoneGroup === null ? undefined : deleteMilestoneGroupAdmin({
		path: {
			milestone_group_id: currentMilestoneGroup.id
		},
		query: {
			dry_run: dry_run
		}
	})} afterDelete={milestoneGroups.refresh}
></DangerousDeleteModal>

{#key showEditMilestoneModal}
	<EditMilestoneModal bind:open={showEditMilestoneModal} bind:milestone={currentMilestone}
		onGroupChanged={() => { showRecalculateStatsModal = true; }}
	></EditMilestoneModal>
{/key}
<RecalculateStatsModal bind:open={showRecalculateStatsModal}
	prompt={i18n.tr.admin.milestoneGroupChangedRecalculatePrompt} />
<DangerousDeleteModal bind:open={showDeleteMilestoneModal} itemName={currentMilestone?.text[i18n.locale]?.title || currentMilestone?.text.de?.title || `#${currentMilestone?.id}`} intendedConfirmCode={i18n.tr.admin.milestone} deleteDryRunnableRequest={(dry_run) =>
 currentMilestone === null ? undefined : deleteMilestone({
		path: {
			milestone_id: currentMilestone.id,
		},
		query: {
			dry_run: dry_run
		}})} afterDelete={milestoneGroups.refresh}>
</DangerousDeleteModal>

<OrderItemsModal bind:open={showOrderItemsModal} items={currentOrderItems} endpoint={currentOrderEndpoint} callback={milestoneGroups.refresh}  />
{:else}
 <AlertMessage title={i18n.tr.userData.alertMessageTitle} message={i18n.tr.userData.alertMessageError} />
{/if}
