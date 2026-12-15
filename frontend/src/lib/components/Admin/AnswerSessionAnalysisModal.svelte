<svelte:options runes={true}/>

<script lang="ts">
import { Alert, Button, Modal, Spinner } from "flowbite-svelte";
import { ThumbsDownOutline, ThumbsUpOutline } from "flowbite-svelte-icons";
import { onMount } from "svelte";
import {
	getMilestoneAnswerSessionAnalysis,
	modifyMilestoneAnswerSession,
} from "#lib/client/sdk.gen.ts";
import type { MilestoneAnswerSessionAnalysis } from "#lib/client/types.gen.ts";
import CancelButton from "#lib/components/Admin/CancelButton.svelte";
import PlotSessionAnalysis from "#lib/components/DataDisplay/PlotSessionAnalysis.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";

let {
	open = $bindable(false),
	answer_session_id = null as number | null,
	callback,
}: {
	open: boolean;
	answer_session_id: number | null;
	callback: () => Promise<void>;
} = $props();

let analysis = $state(null as null | MilestoneAnswerSessionAnalysis);

function childQuestionText(question: Record<string, string>): string {
	return question[i18n.locale];
}

async function set_suspicious(suspicious: boolean) {
	if (!answer_session_id) {
		return;
	}
	const { data, error } = await modifyMilestoneAnswerSession({
		path: {
			answer_session_id: answer_session_id,
		},
		query: {
			suspicious: suspicious,
		},
	});
	if (error || !data) {
		console.log(error);
		alertStore.showAlert(i18n.tr.admin.error, i18n.tr.admin.error, true, false);
	} else {
		await callback();
	}
	open = false;
}

onMount(async () => {
	if (answer_session_id) {
		const { data, error } = await getMilestoneAnswerSessionAnalysis({
			path: {
				answer_session_id: answer_session_id,
			},
		});
		if (error || !data) {
			console.log(error);
		} else {
			analysis = data;
		}
	}
});
</script>

<Modal bind:open size="lg" title={`${i18n.tr.admin.milestoneAnswerSession} ${answer_session_id}`}>
    {#if !analysis}
        <Spinner/>
    {:else}
        <Alert color="gray">
            <div class="flex flex-col gap-3 text-gray-800 dark:text-gray-100 sm:flex-row sm:justify-around">
                <div>
                    {i18n.tr.admin.rmsDifferenceFromAverageScore}: <span
                        class={`text-lg font-bold ${analysis.rms>=1 ? 'text-red-800 dark:text-red-300' : 'text-green-800 dark:text-green-300'}`}>{ Number(analysis.rms).toFixed(2) }</span>
                </div>
                <div>
                    {i18n.tr.admin.childAgeMonths}: <span class="text-lg font-bold">{analysis?.child_age}</span>
                </div>
            </div>
        </Alert>
		{#if analysis.child_answer_flags.length > 0}
			<Alert color="red">
				<strong>{i18n.tr.admin.relevantChildInformation}</strong>
				<ul class="mt-2 list-disc space-y-1 ps-5">
					{#each analysis.child_answer_flags as flag (flag.question_id)}
						<li>
							<strong>{childQuestionText(flag.question)}</strong>: {flag.answer}
							{#if flag.additional_answer?.trim()}
								– {flag.additional_answer}
							{/if}
						</li>
					{/each}
				</ul>
			</Alert>
		{/if}
        <PlotSessionAnalysis data={analysis.answers}/>
    {/if}
    {#snippet footer()}
        <Button color="alternative" class="text-green-800 dark:text-green-300" data-testid="markNotSuspicious" onclick={async () => {await set_suspicious(false)}}>
            <ThumbsUpOutline class="me-2 h-5 w-5 shrink-0"/>{i18n.tr.admin.notSuspicious}
        </Button>
        <Button color="alternative" class="text-red-800 dark:text-red-300" data-testid="markSuspicious" onclick={async () => {await set_suspicious(true)}}>
            <ThumbsDownOutline class="me-2 h-5 w-5 shrink-0"/>{i18n.tr.admin.suspicious}
        </Button>
        <CancelButton onclick={() => {open = false;}}/>
    {/snippet}
</Modal>
