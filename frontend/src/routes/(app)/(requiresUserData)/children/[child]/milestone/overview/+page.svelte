<svelte:options runes={true}/>
<script lang="ts">
import { goto } from "$app/navigation";
import CardDisplay from "#lib/components/DataDisplay/CardDisplay.svelte";
import GalleryDisplay from "#lib/components/DataDisplay/GalleryDisplay.svelte";
import Breadcrumbs from "#lib/components/Navigation/Breadcrumbs.svelte";
import WhiteCircle from "#lib/components/WhiteCircle.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import {
	type MilestoneAnswersToEdit,
	loadMilestoneAnswersToEdit,
} from "#lib/milestoneAnswers.ts";
import {
	childPath,
	milestonePath,
	milestoneView,
	setIncompleteOnly,
} from "#lib/navigation.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { childrenPath } from "#lib/userData.ts";
import type { PageProps } from "./$types";

let { data }: PageProps = $props();
const { group, groupsPath, overviewPath, incompleteOnly } = $derived(
	milestoneView(data),
);

async function setup(): Promise<MilestoneAnswersToEdit | null> {
	if (!group?.milestones.length) {
		await goto(groupsPath, { replace: true });
		return null;
	}
	const response = await loadMilestoneAnswersToEdit(data.child.id, data.mode);
	if (response.error) {
		console.log("Error when retrieving milestone answer session");
		alertStore.showAlert(
			i18n.tr.childData.alertMessageTitle,
			i18n.tr.childData.alertMessageRetrieving,
			true,
			true,
		);
		return null;
	}
	return response.data;
}

const promise = $state(setup());

const breadcrumbdata = $derived([
	{ label: i18n.tr.childData.overviewLabel, href: childrenPath },
	{ label: data.child.name, href: childPath(data.child.id) },
	{ label: i18n.tr.milestone.groupOverviewLabel, href: groupsPath },
	{ label: group?.text?.[i18n.locale]?.title, href: overviewPath },
]);
</script>

{#await promise}
    <p>{i18n.tr.userData.loadingMessage}</p>
{:then answerSession}
    {#if group && answerSession}
    {@const groupId = group.id}
    <div class="mx-auto flex flex-col md:rounded-t-lg">
        <Breadcrumbs data={breadcrumbdata} />
        <h3 class="mt-5 text-xl font-medium text-gray-900 dark:text-white">
            {i18n.tr.milestone.milestonesThatNeedToBeEditedHint}
        </h3>
        <div class="p-4 text-center md:hidden">
            <p class="text-sm text-gray-700 dark:text-gray-400">
                {i18n.tr.milestone.milestoneOverviewMobileHint}
            </p>
        </div>
        <GalleryDisplay bind:showIncompleteOnly={() => incompleteOnly, setIncompleteOnly}>
            {#each group.milestones as milestone}
                {@const title = milestone?.text?.[i18n.locale]?.title ?? ""}
                {@const complete = (answerSession.answers[milestone.id]?.answer ?? -1) >= 0}
                {#if !(incompleteOnly && complete)}
                    <CardDisplay {title}
                                 cardClasses="text-gray-950 bg-milestone-200 hover:bg-milestone-300 dark:text-white dark:bg-milestone-900 dark:hover:bg-milestone-800"
                                 titleClasses="text-center"
                                 onclick={() => goto(milestonePath(data.child.id, data.mode, { group: groupId, milestone: milestone.id, incomplete: incompleteOnly }))}
                    >
                        <div class="mb-4 flex w-full justify-center">
                            <WhiteCircle solid={complete}/>
                        </div>
                    </CardDisplay>
                {/if}
            {/each}
        </GalleryDisplay>
    </div>
    {/if}
{:catch error}
    {alertStore.showAlert(i18n.tr.milestone.alertMessageError, error, true, true)}
{/await}
