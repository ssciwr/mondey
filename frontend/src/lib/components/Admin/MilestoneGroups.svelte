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
import {
	createMilestone,
	createMilestoneGroupAdmin,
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

async function addMilestoneGroup() {
	const { data, error } = await createMilestoneGroupAdmin();
	if (error || data === undefined) {
		console.log(error);
		currentMilestoneGroup = null;
		return;
	}
	console.log(data);
	currentMilestoneGroup = data;
	await milestoneGroups.refresh();
	void updateView({ group: null }, true);
	showEditMilestoneGroupModal = true;
}

async function addMilestone(milestoneGroupId: number) {
	const { data, error } = await createMilestone({
		path: { milestone_group_id: milestoneGroupId },
	});
	if (error) {
		console.log(error);
		currentMilestone = null;
		return;
	}
	console.log(data);
	currentMilestone = data;
	showEditMilestoneModal = true;
}
</script>

{#if i18n.locale}
{#if milestoneGroups.data}
	<Table>
		<TableHead>
			<TableHeadCell colspan={4}>{i18n.tr.admin.milestoneGroups}</TableHeadCell>
		</TableHead>
		<TableBody>
			{#each milestoneGroups.data as milestoneGroup (milestoneGroup.id)}
				{@const groupTitle = milestoneGroup.text[i18n.locale]?.title}
				<TableBodyRow
					onclick={() => {
						void updateView({ group: openGroupId === milestoneGroup.id ? null : milestoneGroup.id }, true);
					}}
					class={`${openGroupId === null || openGroupId === milestoneGroup.id ? 'opacity-100' : 'opacity-25'} ${openGroupId === milestoneGroup.id ? 'bg-blue-100' : ''}`}
				>
					<TableBodyCell>
						{#if openGroupId === milestoneGroup.id}
							<ChevronUpOutline />
						{:else}
							<ChevronDownOutline />
						{/if}
					</TableBodyCell>
					<TableBodyCell>
						<img
							src={milestoneGroupImageUrl(milestoneGroup.id)}
							width="64"
							height="64"
							alt={groupTitle}
							class="p-2"
						/>
					</TableBodyCell>
					<TableBodyCell>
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
				{#if openGroupId === milestoneGroup.id}
					<TableBodyRow class="bg-blue-100">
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
													<img
														src={`${import.meta.env.VITE_MONDEY_API_URL}/static/m/${milestone.images[0].id}.webp`}
														width="64"
														height="64"
														alt={milestoneTitle}
														class="p-2"
													/>
												{/if}
											</TableBodyCell>
											<TableBodyCell>{milestoneTitle}</TableBodyCell>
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
<DangerousDeleteModal bind:open={showDeleteMilestoneGroupModal} intendedConfirmCode={i18n.tr.admin.milestones}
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
<DangerousDeleteModal bind:open={showDeleteMilestoneModal} intendedConfirmCode={i18n.tr.admin.milestone} deleteDryRunnableRequest={(dry_run) =>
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
