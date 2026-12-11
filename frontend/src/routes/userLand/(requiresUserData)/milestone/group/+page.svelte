<svelte:options runes={true}/>
<script lang="ts">
import { goto } from "$app/navigation";
import { Button, Spinner } from "flowbite-svelte";
import {
	GridPlusSolid,
	RectangleListOutline,
	UserSettingsOutline,
} from "flowbite-svelte-icons";
import { buttonClasses } from "#lib/buttonClasses.ts";
import {
	type MilestonePublic,
	completeMilestoneAnswerSession,
	getAdminSettings,
} from "#lib/client/index.ts";
import CardDisplay from "#lib/components/DataDisplay/CardDisplay.svelte";
import GalleryDisplay from "#lib/components/DataDisplay/GalleryDisplay.svelte";
import Progress from "#lib/components/DataDisplay/Progress.svelte";
import Breadcrumbs from "#lib/components/Navigation/Breadcrumbs.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import {
	type MilestoneAnswersToEdit,
	loadMilestoneAnswersToEdit,
	loadMilestoneGroupsToAnswer,
} from "#lib/milestoneAnswers.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { currentChild } from "#lib/stores/childrenStore.svelte.ts";
import { contentStore } from "#lib/stores/contentStore.svelte.ts";
import { translationIds } from "#lib/translations.ts";
import { formatLocalizedDate } from "#lib/util.ts";

function computeProgress(
	milestones: MilestonePublic[] | undefined,
	answerSession: MilestoneAnswersToEdit,
): number {
	if (milestones === undefined) {
		return 0;
	}
	if (milestones.length === 0) {
		return 0;
	}
	const answeredMilestones = milestones.filter((item) => {
		return (
			item.id in answerSession.answers &&
			answerSession.answers[item.id].answer >= 0
		);
	}).length;
	return answeredMilestones / milestones.length;
}

type MilestoneGroupDisplayData = {
	title: string;
	text: string;
	progress: number;
	onclick: () => void;
	disabled: boolean;
};

type SetupResult = {
	milestoneGroupData: MilestoneGroupDisplayData[];
	showProgress: boolean;
	answerSession: MilestoneAnswersToEdit;
};

async function setup(): Promise<SetupResult | null> {
	await currentChild.load_data();

	if (currentChild.id === null || currentChild.id === undefined) {
		console.log("Error when retrieving child data");
		await goto("/userLand/children");
		return null;
	}

	// Check admin settings for showing progress indicators
	let showProgress = true;
	try {
		const response = await getAdminSettings();
		if (response.data) {
			showProgress =
				!response.data.hide_milestone_group_feedback &&
				!response.data.hide_all_feedback;
		}
	} catch (e) {
		console.log(
			"Failed to load admin settings, showing progress indicators by default",
			e,
		);
	}

	const milestoneGroups = await loadMilestoneGroupsToAnswer(currentChild.id);

	if (milestoneGroups.error) {
		console.log("Error when retrieving milestone group data");
		alertStore.showAlert(
			i18n.tr.milestone.alertMessageError,
			i18n.tr.milestone.alertMessageRetrieving + milestoneGroups.error.detail,
			true,
			false,
		);
		return null;
	}

	const answerSession = await loadMilestoneAnswersToEdit(currentChild.id);

	if (answerSession.error) {
		console.log("Error when retrieving answer data");
		alertStore.showAlert(
			i18n.tr.milestone.alertMessageError,
			i18n.tr.milestone.alertMessageRetrieving + answerSession.error.detail,
			true,
			false,
		);
		return null;
	}

	const milestoneGroupData = milestoneGroups.data.map((item) => {
		return {
			title: item?.text?.[i18n.locale]?.title ?? "",
			text: item?.text?.[i18n.locale]?.desc ?? "",
			progress: computeProgress(item.milestones, answerSession.data),
			disabled: item.milestones.length === 0,
			onclick: () => {
				contentStore.milestoneGroup = item.id;
				contentStore.milestoneGroupData = item;
				contentStore.showIncompleteMilestonesOnly = false;
				goto("/userLand/milestone/overview");
			},
		};
	});

	return {
		milestoneGroupData,
		showProgress,
		answerSession: answerSession.data,
	};
}

let completing = $state(false);

async function completeRound(sessionId: number) {
	if (completing) return;
	completing = true;
	try {
		const { error } = await completeMilestoneAnswerSession({
			path: { milestone_answer_session_id: sessionId },
		});
		if (error) throw error;
		await goto("/userLand/children/feedback");
	} catch {
		alertStore.showAlert(
			i18n.tr.milestone.alertMessageError,
			i18n.tr.milestone.completeRoundError ||
				translationIds.milestone.completeRoundError,
			true,
			false,
		);
	} finally {
		completing = false;
	}
}

const breadcrumbdata: any[] = [
	{
		label: i18n.tr.childData.overviewLabel,
		onclick: () => {
			goto("/userLand/children");
		},
		symbol: GridPlusSolid,
	},
	{
		label: currentChild.name,
		symbol: UserSettingsOutline,
		onclick: () => {
			goto("/userLand/children/registration");
		},
	},
	{
		label: i18n.tr.milestone.groupOverviewLabel,
		symbol: RectangleListOutline,
		onclick: () => {
			goto("/userLand/milestone/group");
		},
	},
];

let promise = $state(setup());
let showIncompleteOnly = $state(false);
</script>

{#await promise}
    <Spinner/>
    <p>{i18n.tr.userData.loadingMessage}</p>
{:then result}
    {#if result}
        {@const milestoneGroups = result.milestoneGroupData}
        {@const showProgress = result.showProgress}
        {@const round = result.answerSession.round}
        <div class="flex flex-col md:rounded-t-lg">
            <Breadcrumbs data={breadcrumbdata} stayExpanded={true} />
            <h3 class="mt-5 text-xl font-medium text-gray-900 dark:text-white">
                {i18n.tr.milestone.milestoneGroupSelectionHint}
            </h3>
            {#if round === null}
                <p class="mt-2 text-gray-700 dark:text-gray-300">
                    {i18n.tr.milestone.continuousObservationHint || translationIds.milestone.continuousObservationHint}
                </p>
                {#if showProgress}
                    <p class="mt-2 text-gray-700 dark:text-gray-300">
                        {i18n.tr.milestone.continuousObservationProgressHint || translationIds.milestone.continuousObservationProgressHint}
                    </p>
                {/if}
            {:else}
                {#if showProgress}
                    <p class="mt-2 text-gray-700 dark:text-gray-300">
                        {i18n.tr.milestone.milestoneGroupProgressHint}
                    </p>
                {/if}
                <p class="mt-2 text-gray-700 dark:text-gray-300">
                    {i18n.tr.milestone.milestoneGroupDeadline.replace("{deadline}", formatLocalizedDate(new Date(round.deadline), i18n.locale))}
                </p>
                {#if round.can_complete}
                    <div class="my-4 flex justify-start">
                        <Button type="button" class={buttonClasses.primary} disabled={completing} onclick={() => completeRound(round.id)}>
                            {i18n.tr.milestone.completeRound || translationIds.milestone.completeRound}
                        </Button>
                    </div>
                {/if}
            {/if}
            <GalleryDisplay bind:showIncompleteOnly={showIncompleteOnly}>
                {#each milestoneGroups as milestoneGroup}
                    {#if !(showIncompleteOnly && (milestoneGroup.disabled || milestoneGroup.progress === 1.0))}
                        <CardDisplay title={milestoneGroup.title}
                                     text={milestoneGroup.text}
                                     onclick={milestoneGroup.onclick}
                                     disabled={milestoneGroup.disabled}
                                     cardClasses={`dark:text-white text-white bg-milestone-700 dark:bg-milestone-900 ${milestoneGroup.disabled ? '' : 'hover:bg-milestone-800 dark:hover:bg-milestone-700'}`}
                        >
                            {#if showProgress}
                                <Progress progress={milestoneGroup.progress} color="#556499"/>
                            {/if}
                        </CardDisplay>
                    {/if}
                {/each}
            </GalleryDisplay>
        </div>
    {/if}
{:catch error}
    {alertStore.showAlert(i18n.tr.milestone.alertMessageError, error.message, true, true, () => goto("/userLand/milestone/overview"))}
{/await}
