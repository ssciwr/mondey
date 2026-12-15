<svelte:options runes={true} />

<script lang="ts">
import {
	Table,
	TableBody,
	TableBodyCell,
	TableBodyRow,
	TableHead,
	TableHeadCell,
} from "flowbite-svelte";

import { onMount } from "svelte";
import {
	deleteChildQuestion,
	deleteUserQuestion,
	orderChildQuestionsAdmin,
	orderUserQuestionsAdmin,
} from "#lib/client/sdk.gen.ts";
import type {
	ChildQuestionAdmin,
	UserQuestionAdmin,
} from "#lib/client/types.gen.ts";
import AddButton from "#lib/components/Admin/AddButton.svelte";
import DeleteButton from "#lib/components/Admin/DeleteButton.svelte";
import EditButton from "#lib/components/Admin/EditButton.svelte";
import EditQuestionModal from "#lib/components/Admin/EditQuestionModal.svelte";
import OrderItemsModal from "#lib/components/Admin/OrderItemsModal.svelte";
import ReorderButton from "#lib/components/Admin/ReorderButton.svelte";
import DangerousDeleteModal from "#lib/components/DangerousDeleteModal.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import {
	childQuestions,
	userQuestions,
} from "#lib/stores/adminStore.svelte.ts";
import AlertMessage from "../AlertMessage.svelte";

let currentQuestion = $state(
	undefined as UserQuestionAdmin | ChildQuestionAdmin | undefined,
);
let currentQuestionId = $state(null as number | null);
let showEditQuestionModal = $state(false);
let showDeleteModal = $state(false);
let { kind }: { kind: "user" | "child" } = $props();
let currentOrderItems = $state([] as Array<{ id: number; text: string }>);
let showOrderItemsModal = $state(false);

const order = $derived(
	kind === "child" ? orderChildQuestionsAdmin : orderUserQuestionsAdmin,
);
const questions = $derived(kind === "child" ? childQuestions : userQuestions);

function addQuestion() {
	currentQuestion = {
		id: 0,
		component: "select",
		options: "",
		additional_option: "",
		required: false,
		visibility: false,
		text: Object.fromEntries(
			i18n.locales.map((lang_id) => [
				lang_id,
				{ lang_id, question: "", options: "" },
			]),
		),
	};
	showEditQuestionModal = true;
}

function doDeleteQuestion(dry_run = true) {
	if (!currentQuestionId) {
		return;
	}
	const query = { dry_run: dry_run };
	return kind === "child"
		? deleteChildQuestion({
				path: { child_question_id: currentQuestionId },
				query,
			})
		: deleteUserQuestion({
				path: { user_question_id: currentQuestionId },
				query,
			});
}

onMount(async () => {
	await questions.refresh();
});
</script>

{#if i18n.locale}
<div class="mb-3 flex flex-wrap items-center gap-2">
<h3 class="me-auto text-xl font-medium text-gray-900 dark:text-white">
	{i18n.tr.admin[`${kind}Questions`]}
</h3>
	<ReorderButton
			onclick={() => {
						currentOrderItems = questions.data.map((question) => {return {id: question.id, text: question?.text?.[i18n.locale]?.question ?? ''};});
						showOrderItemsModal = true;
					}}
	/>
	<AddButton onclick={addQuestion} />
</div>
<Table>
	<TableHead>
		<TableHeadCell>{i18n.tr.admin.question}</TableHeadCell>
		<TableHeadCell>{i18n.tr.admin.questionInputType}</TableHeadCell>
		<TableHeadCell>{i18n.tr.admin.actions}</TableHeadCell>
	</TableHead>
	<TableBody>
		{#each questions.data as question (question.id)}
			<TableBodyRow>
				<TableBodyCell class="min-w-40 whitespace-normal wrap-anywhere">
					{question?.text?.[i18n.locale]?.question}
				</TableBodyCell>
				<TableBodyCell>
					{question.component === "select" ? i18n.tr.admin.questionChoice : i18n.tr.admin.questionText}
				</TableBodyCell>
				<TableBodyCell>
					<EditButton
						onclick={() => {
							currentQuestion = $state.snapshot(question);
							showEditQuestionModal = true;
						}}
					/>
					<DeleteButton
						onclick={() => {
							currentQuestionId = question.id;
							currentQuestion = question;
							showDeleteModal = true;
						}}
					/>
				</TableBodyCell>
			</TableBodyRow>
		{/each}
	</TableBody>
</Table>

{#key showEditQuestionModal}
	<EditQuestionModal
		{kind}
		bind:open={showEditQuestionModal}
		question={currentQuestion}
	/>
{/key}
<DangerousDeleteModal itemName={currentQuestion?.text?.[i18n.locale]?.question || currentQuestion?.name || `#${currentQuestionId}`} bind:open={showDeleteModal}
					  deleteDryRunnableRequest={doDeleteQuestion}
					  afterDelete={questions.refresh}
					  intendedConfirmCode={i18n.tr.admin.delete}
/>

<OrderItemsModal bind:open={showOrderItemsModal} items={currentOrderItems} endpoint={order} callback={questions.refresh}/>
{:else}
	<AlertMessage title={i18n.tr.userData.alertMessageTitle} message={i18n.tr.userData.alertMessageError} />
{/if}
