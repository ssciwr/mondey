<svelte:options runes={true} />

<script lang="ts">
import { goto } from "$app/navigation";
import { Accordion, AccordionItem, Button, Modal } from "flowbite-svelte";
import {
	ArrowLeftOutline,
	ArrowRightOutline,
	EditOutline,
	ExclamationCircleSolid,
	GridOutline,
	GridPlusSolid,
	InfoCircleSolid,
	QuestionCircleSolid,
	RectangleListOutline,
	UserSettingsOutline,
} from "flowbite-svelte-icons";
import { onMount } from "svelte";
import type { MilestonePublic } from "#lib/client/index.ts";
import MilestoneButton from "#lib/components/MilestoneButton.svelte";
import Breadcrumbs from "#lib/components/Navigation/Breadcrumbs.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import {
	type MilestoneAnswersToEdit,
	loadMilestoneAnswersToEdit,
	saveMilestoneAnswer,
} from "#lib/milestoneAnswers.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { currentChild } from "#lib/stores/childrenStore.svelte.ts";
import { contentStore } from "#lib/stores/contentStore.svelte.ts";
import { translationIds } from "#lib/translations.ts";
import { formatLocalizedDate } from "#lib/util.ts";

onMount(() => {
	if (contentStore.milestoneGroupData?.milestones) {
		currentMilestone =
			contentStore.milestoneGroupData.milestones[currentMilestoneIndex];
	}
});

const answerIndices = [0, 1, 2, 3, -1] as const;

const imageInterval = 5000;
setInterval(() => {
	if (currentMilestone?.images && currentMilestone.images.length > 0) {
		currentImageIndex =
			(currentImageIndex + 1) % currentMilestone.images.length;
	}
}, imageInterval);

function backToGroupMilestones() {
	return goto("/userLand/milestone/overview");
}

function prevMilestone() {
	// with no previous milestone to go back to, go back to the group's milestones
	if (continuousObservation || currentMilestoneIndex === 0) {
		void backToGroupMilestones();
		return;
	}
	if (!contentStore.milestoneGroupData?.milestones) {
		return;
	}
	currentMilestoneIndex -= 1;
	currentImageIndex = 0;
	currentMilestone =
		contentStore.milestoneGroupData.milestones[currentMilestoneIndex];
}

// true while an answer is being saved, to ignore further answers until the next milestone is shown
let savingAnswer = false;

async function selectAnswer(answer: number) {
	if (
		savingAnswer ||
		!contentStore.milestoneGroupData?.milestones ||
		!currentMilestone ||
		!milestoneAnswerSession ||
		currentChild.id === null
	) {
		return;
	}
	if (answer === -1) {
		await goToNextMilestone();
		return;
	}
	const milestone = currentMilestone;
	const answerSession = milestoneAnswerSession;
	savingAnswer = true;
	try {
		const { data, error } = await saveMilestoneAnswer(
			currentChild.id,
			answerSession,
			milestone.id,
			answer,
		);
		if (error) {
			console.log(error);
			return;
		}
		answerSession.answers[`${milestone.id}`] = data;
		// once the last milestone of a round is answered, go back to complete it
		if (
			answerSession.round !== null &&
			!contentStore.showIncompleteMilestonesOnly &&
			!answerSession.round.can_complete &&
			Object.values(answerSession.answers).every(({ answer }) => answer >= 0)
		) {
			await goto("/userLand/milestone/group");
			return;
		}
		await goToNextMilestone();
	} catch (error) {
		console.log(error);
	} finally {
		savingAnswer = false;
	}
}

async function goToNextMilestone() {
	if (continuousObservation) {
		await backToGroupMilestones();
		return;
	}
	const milestones: MilestonePublic[] | undefined =
		contentStore.milestoneGroupData?.milestones;
	if (!milestones) return;

	const incompleteOnly = contentStore.showIncompleteMilestonesOnly;
	const nextIndex = incompleteOnly
		? milestones.findIndex(
				(milestone, index) =>
					index > currentMilestoneIndex &&
					(milestoneAnswerSession?.answers[milestone.id]?.answer ?? -1) < 0,
			)
		: currentMilestoneIndex + 1;
	if (nextIndex === -1 || nextIndex >= milestones.length) {
		goto(
			incompleteOnly
				? "/userLand/milestone/overview"
				: "/userLand/milestone/group",
		);
		return;
	}
	currentMilestoneIndex = nextIndex;
	currentImageIndex = 0;
	currentMilestone = milestones[nextIndex];
}

async function setup() {
	if (currentChild.id === null || currentChild.id === undefined) {
		console.log("No current child");
		await goto("/userLand/children");
		return;
	}

	const response = await loadMilestoneAnswersToEdit(currentChild.id);

	if (response.error) {
		console.log("Error when retrieving milestone answer session");
		alertStore.showAlert(
			i18n.tr.milestone.alertMessageError,
			`${i18n.tr.milestone.alertMessageRetrieving} ${response.error.detail}`,
			true,
			false,
		);
		milestoneAnswerSession = undefined;
	} else {
		milestoneAnswerSession = response.data;
	}
}

let milestoneAnswerSession = $state(
	null as MilestoneAnswersToEdit | null | undefined,
);
// in continuous observation one milestone is picked at a time, from the group's milestones
const continuousObservation = $derived(milestoneAnswerSession?.round === null);
let currentMilestoneIndex = $state(contentStore.milestoneIndex);
let currentMilestone = $state(undefined as MilestonePublic | undefined);
let modalImagePreviewOpen = $state(false);
const currentAnswer = $derived(
	milestoneAnswerSession?.answers[`${currentMilestone?.id}`],
);
const lastAnswerText = $derived.by(() => {
	if (!currentAnswer?.answered_at) return;

	const text =
		i18n.tr.milestone.lastAnswerWithDate ||
		translationIds.milestone.lastAnswerWithDate;
	const formattedDate = formatLocalizedDate(
		new Date(currentAnswer.answered_at),
		i18n.locale,
	);
	return text.replace("{date}", formattedDate);
});
let currentImageIndex = $state(0);
const promise = setup();
const breadcrumbdata = $derived([
	{
		label: i18n.tr.childData.overviewLabel,
		onclick: () => {
			goto("/userLand/children");
		},
		symbol: GridPlusSolid,
	},
	{
		label: currentChild.name,
		onclick: () => {
			goto("/userLand/children/registration");
		},
		symbol: UserSettingsOutline,
	},
	{
		label: i18n.tr.milestone.groupOverviewLabel,
		onclick: () => {
			goto("/userLand/milestone/group");
		},
		symbol: RectangleListOutline,
	},
	{
		label: contentStore.milestoneGroupData.text[i18n.locale].title,
		onclick: () => {
			goto("/userLand/milestone/overview");
		},
		symbol: GridOutline,
	},
	{
		label: `${currentMilestoneIndex + 1}/${contentStore.milestoneGroupData.milestones.length}`,
		symbol: EditOutline,
	},
]);
</script>

{#await promise}
    <p>{i18n.tr.userData.loadingMessage}</p>
{:then}
    <div class="mx-auto flex flex-col md:rounded-t-lg">
        {#if i18n.locale && contentStore.milestoneGroupData && contentStore.milestoneGroupData.text && contentStore.milestoneGroupData.milestones && currentMilestone && currentMilestone.text && currentMilestone.images}

            <Breadcrumbs data={breadcrumbdata} stayExpanded={true} />

            <div class="flex w-full flex-col md:flex-row pt-3">
                {#if currentMilestone.images.length > 0}
                    <div class="relative w-full h-48 md:w-1/5 md:h-48 lg:h-64 xl:h-80 2xl:h-96 overflow-hidden mt-1.5">
                        <button
                                type="button"
                                class="absolute inset-0 w-full h-full focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-primary-500"
                                aria-label={i18n.tr.milestone.openImagePreview ?? translationIds.milestone.openImagePreview}
                                aria-haspopup="dialog"
                                onclick={() => { modalImagePreviewOpen = true; }}
                        >
                            {#each currentMilestone.images as image, imageIndex}
                                <img
                                        class={` min-w-20 absolute top-0 left-0 w-full h-full object-cover transition duration-1000 ease-in-out ${imageIndex === currentImageIndex ? 'opacity-100' : 'opacity-0'}`}
                                        src={`${import.meta.env.VITE_MONDEY_API_URL}/static/m/${image.id}.webp`}
                                        alt=""
                                />
                            {/each}
                        </button>
                        <Modal bind:open={modalImagePreviewOpen} size="xl" autoclose>
                            <button type="button" class="block w-full p-2"
                                    aria-label={i18n.tr.milestone.closeImagePreview ?? translationIds.milestone.closeImagePreview}
                                    onclick={()=>{modalImagePreviewOpen=false}}>
                                {#if currentMilestone?.images && currentMilestone.images.length > 0}
                                    <img
                                            class="w-full rounded-lg"
                                            src={`${import.meta.env.VITE_MONDEY_API_URL}/static/m/${currentMilestone.images[currentImageIndex].id}.webp`}
                                            alt=""
                                    />
                                {/if}
                            </button>
                        </Modal>
                    </div>
                {/if}
                <div class="m-2 md:m-4 md:w-3/5">
                    <h2 class="mb-2 text-2xl font-bold text-gray-700 dark:text-gray-400">
                        {currentMilestone.text[i18n.locale].title}
                    </h2>
                    <p class="mb-2 text-base">{currentMilestone.text[i18n.locale].desc}</p>
                    {#key currentMilestone.id}
                    <Accordion flush multiple>
                        {#if currentMilestone.text[i18n.locale].obs?.length}
                            <AccordionItem open>
                            {#snippet header()}
                            <span class="flex gap-2 text-base text-gray-700 dark:text-gray-400">
                                <InfoCircleSolid class="mt-0.5" />
                                <span>{i18n.tr.milestone.observation}</span>
                            </span>
                            {/snippet}
                                <p class="whitespace-pre-line">
                                    {currentMilestone.text[i18n.locale].obs}
                                </p>
                            </AccordionItem>
                        {/if}

                        {#if currentMilestone.text[i18n.locale].help?.length}
                        <AccordionItem>
                            {#snippet header()}
                            <span class="flex gap-2 text-base text-gray-700 dark:text-gray-400">
                                <QuestionCircleSolid class="mt-0.5" />
                                <span>{i18n.tr.milestone.help}</span>
                            </span>
                            {/snippet}
                                <p class="whitespace-pre-line">
                                    {currentMilestone.text[i18n.locale].help}
                                </p>
                            </AccordionItem>
                        {/if}

                        {#if currentMilestone.text[i18n.locale].importance?.length}
                        <AccordionItem>
                            {#snippet header()}
                            <span class="flex gap-2 text-base text-gray-700 dark:text-gray-400">
                                <ExclamationCircleSolid class="mt-0.5" />
                                <span>{i18n.tr.milestone.importance}</span>
                            </span>
                            {/snippet}
                                <p class="whitespace-pre-line">
                                    {currentMilestone.text[i18n.locale].importance}
                                </p>
                            </AccordionItem>
                        {/if}
                    </Accordion>
                    {/key}
                </div>
                <div class="md:w-1/5 m-1 mt-0 flex flex-col justify-items-stretch rounded-lg">
                    <div class="p-2 text-center md:hidden">
                        <p class="text-sm text-gray-700 dark:text-gray-400">
                            {i18n.tr.milestone.milestoneDescriptionMobileHint}
                        </p>
                    </div>
                    {#if lastAnswerText}
                        <p class="mx-1 mb-3 text-center text-balance font-medium text-primary-900 italic dark:text-primary-300">
                            {lastAnswerText}
                        </p>
                    {/if}
                    {#each answerIndices as answerIndex}
                        <MilestoneButton
                                index={answerIndex}
                                selected={answerIndex !== -1 && currentAnswer?.answer === answerIndex}
                                onClick={() => { void selectAnswer(answerIndex); }}
                                tooltip={i18n.tr.milestone[`answer${answerIndex}Desc`]}
                        >
                            {i18n.tr.milestone[`answer${answerIndex}Text`]}
                        </MilestoneButton>
                    {/each}
                    <div class="md:hidden px-2 py-1 text-sm text-left rounded-md border-gray-200 border-2 mt-4 p-2 pt-4">
                        <h4>{i18n.tr.milestone.adviceOnAnswerLevel}</h4>
                        {#each answerIndices as answerIndex}
                            <div class="mb-2 mt-3">
                                <div><b>
                                    <span class={`inline-block size-[1.2em] mx-[0.2em] rounded-full align-middle bg-milestone-answer-${answerIndex}`}></span>
                                    {i18n.tr.milestone[`answer${answerIndex}Text`]}:</b></div>
                                <p><small>{i18n.tr.milestone[`answer${answerIndex}Desc`]}</small></p>
                            </div>
                        {/each}
                    </div>

                    <div class="flex flex-row justify-center ">
                        <Button
                                color="light"
                                onclick={prevMilestone}
                                class="m-1 mt-4 text-gray-700 dark:text-gray-400"
                        >
                            <ArrowLeftOutline class="me-2 h-5 w-5 text-gray-700 dark:text-gray-400" />
                            {i18n.tr.milestone.prev}
                        </Button>
                    </div>
                </div>
            </div>
        {/if}
    </div>
{:catch error}
    {alertStore.showAlert(i18n.tr.milestone.alertMessageError, error.message, true, true, () => goto("/userLand/milestone/overview"))}
{/await}
