<svelte:options runes={true} />
<script lang="ts">
import { goto } from "$app/navigation";
import DOMPurify from "dompurify";
import {
	Accordion,
	AccordionItem,
	Button,
	Heading,
	Hr,
	Modal,
	Spinner,
	TabItem,
	Tabs,
} from "flowbite-svelte";
import {
	ChartLineUpOutline,
	CheckCircleSolid,
	CircleMinusSolid,
	ExclamationCircleSolid,
	FlagOutline,
	GridPlusSolid,
	QuestionCircleSolid,
	UserSettingsOutline,
} from "flowbite-svelte-icons";
import { onMount } from "svelte";
import { buttonClasses } from "#lib/buttonClasses.ts";
import {
	type AdminSettingsPublic,
	getAdminSettings,
} from "#lib/client/index.ts";
import {
	type GetSummaryFeedbackForAnswersessionResponse,
	type MilestoneAnswerSessionPublic,
	type MilestoneGroupPublic,
	type MilestonePublic,
	type ValidationError,
	getChildren,
	getCompletedMilestoneAnswerSessions,
	getDetailedFeedbackForAnswersession,
	getMilestonegroupsForSession,
	getSummaryFeedbackForAnswersession,
} from "#lib/client/index.ts";
import AlertMessage from "#lib/components/AlertMessage.svelte";
import Breadcrumbs from "#lib/components/Navigation/Breadcrumbs.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { currentChild } from "#lib/stores/childrenStore.svelte.ts";
import { user } from "#lib/stores/userStore.svelte.ts";
import { translationIds } from "#lib/translations.ts";
import {
	answerSessionIdsNewestFirst,
	formatLocalizedDate,
	isCurrentAnswerSession,
	overallFeedback,
} from "#lib/util.ts";

type CompletedAnswerSession = MilestoneAnswerSessionPublic & {
	completed_at: string;
};

// data needed for displaying the page's content
let alertMessage = $state(
	i18n.tr.childData.alertMessageError as string | ValidationError[] | undefined,
);
let milestoneGroups = $state(
	{} as Record<number, Record<number, MilestoneGroupPublic>>,
);
let detailed = $state({}) as Record<number, any>; // detailed feedback for each milestone
let summary = $state({}) as Record<number, any>; // summary feedback for each milestonegroup
let answerSessions = $state({}) as Record<number, CompletedAnswerSession>;
let reviewDeadline = $state<Date>();
let adminSettings = $state({
	hide_milestone_feedback: false,
	hide_milestone_group_feedback: false,
	hide_all_feedback: false,
} as AdminSettingsPublic);

// helpers
const breakpoints = {
	sm: 640,
	md: 768,
	lg: 1024,
	xl: 1280,
	"2xl": 1536,
};
let windowWidth = $state(0);

// adjustment of displayed data based on current window width
onMount(() => {
	// Set initial width
	windowWidth = window.innerWidth;

	// Add event listener
	const handleResize = () => {
		windowWidth = window.innerWidth;
	};

	window.addEventListener("resize", handleResize);

	// Clean up event listener when component unmounts
	return () => {
		window.removeEventListener("resize", handleResize);
	};
});

let numShownAnswersessions = $derived.by(() => {
	if (windowWidth >= breakpoints["2xl"]) {
		return 10;
	}
	if (windowWidth >= breakpoints.xl) {
		return 8;
	}
	if (windowWidth >= breakpoints.lg) {
		return 6;
	}
	if (windowWidth >= breakpoints.md) {
		return 4;
	}
	if (windowWidth >= breakpoints.sm) {
		return 3;
	}
	return 2;
});

// if the latest answer session is too old to count as current, an extra
// "current" tab without feedback is shown in front of the answer sessions
const sessionIds = $derived(answerSessionIdsNewestFirst(answerSessions));
const latestSession = $derived(answerSessions[sessionIds[0]]);
const latestSessionIsCurrent = $derived(
	latestSession !== undefined &&
		isCurrentAnswerSession(latestSession.created_at),
);

let relevant_sessionkeys = $derived.by(() => {
	const upper_limit = Math.min(
		latestSessionIsCurrent
			? numShownAnswersessions
			: Math.max(1, numShownAnswersessions - 1),
		sessionIds.length,
	);
	return sessionIds.slice(0, upper_limit);
}); // record the keys of the answersessions that are currently displayed

// other helper state variables
let showMoreInfo = $state(false);
let showHelp = $state(false);

// promises to load the data and steer page loading
let sessionPromise = $state(loadAnswersessions());
let adminSettingsPromise = $state(loadAdminSettings());

// data defining the legend for the feedback
let milestonePresentation = [
	{
		icon: CheckCircleSolid,
		text: i18n.tr.milestone.recommendOk,
		short: i18n.tr.milestone.recommendOkShort,
		class: "text-feedback-0 w-16",
		showExplanation: false,
	},
	{
		icon: QuestionCircleSolid,
		text: i18n.tr.milestone.recommendWatch,
		short: i18n.tr.milestone.recommendWatchShort,
		class: "text-feedback-1 w-16",
		showExplanation: false,
	},
	{
		icon: ExclamationCircleSolid,
		text: i18n.tr.milestone.recommendHelp,
		short: i18n.tr.milestone.recommendHelpShort,
		class: "text-feedback-2 w-16 ",
		showExplanation: false,
	},
];

// data defining where the breadcrumb elements should lead to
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
		onclick: () => {
			goto("/userLand/children/registration");
		},
		symbol: UserSettingsOutline,
	},
	{
		label: i18n.tr.milestone.feedbackTitle,
		onclick: () => {
			goto("/userLand/children/feedback");
		},
		symbol: ChartLineUpOutline,
	},
];

// functions needed for making decisions about page rendering and for doing some
// data preprocessing:
/**
 * Load admin settings from the API
 * @return {Promise<void>} nothing
 */
async function loadAdminSettings(): Promise<void> {
	try {
		const response = await getAdminSettings();
		if (response.data) {
			adminSettings = response.data;
		}
	} catch (error) {
		console.error("Failed to load admin settings:", error);
	}
}

/**
 * Get the answersessions for the child we are concerned with from the database.
 * @summary Get the answersessions for the child we are concerned with from the database, set the sessionkeys as a sorted and reversed list of keys that we get from the response, and set the relevant_sessionkeys to be the interval of sessionkeys that we want to show.
 * @return {Promise<void>} nothing
 */
async function loadAnswersessions(): Promise<void> {
	if (!user.data) {
		await user.load();
	}
	await currentChild.load_data();
	if (currentChild.id === null || user.id === null) {
		await goto("/userLand/children");
		return;
	}

	// load all answersessions initially
	const responseAnswerSessions = await getCompletedMilestoneAnswerSessions({
		path: { child_id: currentChild.id },
	});

	if (responseAnswerSessions.error) {
		alertStore.showAlert(
			i18n.tr.childData.alertMessageTitle,
			i18n.tr.childData.alertMessageRetrieving,
			true,
			false,
		);
		return;
	}
	// The endpoint returns completed sessions, whose dates are set on completion or backfilled.
	answerSessions = responseAnswerSessions.data as Record<
		number,
		CompletedAnswerSession
	>;
	if (latestSession) {
		await Promise.all([
			loadData(latestSession.id),
			latestSessionIsCurrent ? undefined : loadReviewDeadline(currentChild.id),
		]);
	}
}

async function loadReviewDeadline(childId: number): Promise<void> {
	const { data } = await getChildren();
	const child = data?.find((entry) => entry.id === childId);
	if (!child) {
		return;
	}
	const remainingSeconds =
		child.active_answer_session && child.session_remaining_seconds > 0
			? child.session_remaining_seconds
			: child.session_duration_seconds;
	if (remainingSeconds > 0) {
		reviewDeadline = new Date(Date.now() + remainingSeconds * 1000);
	}
}

function formatCompletionDate(session: CompletedAnswerSession): string {
	return formatLocalizedDate(new Date(session.completed_at), i18n.locale);
}

function outdatedFeedbackText(
	session: CompletedAnswerSession,
	deadline: Date | undefined,
): string {
	if (!deadline) {
		return (
			i18n.tr.milestone.noCurrentFeedback ||
			translationIds.milestone.noCurrentFeedback
		);
	}
	const text =
		i18n.tr.milestone.noCurrentFeedbackWithDates ||
		translationIds.milestone.noCurrentFeedbackWithDates;
	return text
		.replace("{updatedDate}", formatCompletionDate(session))
		.replace("{deadline}", formatLocalizedDate(deadline, i18n.locale));
}

/**
 * Load the summary feedback for the relevant answersessions.
 * @param {number} requested_answersession - Answersessionkey for which we want to load the summary feedback
 * @return {Promise<Promise< GetSummaryFeedbackForAnswersessionResponse | null>>} The summary feedback for the requested answersession
 */
async function loadSummaryFeedbackFor(
	requested_answersession: number,
): Promise<GetSummaryFeedbackForAnswersessionResponse | null> {
	if (
		requested_answersession in summary &&
		requested_answersession in milestoneGroups
	) {
		return summary[requested_answersession];
	}

	const milestoneGroupResponse = await getMilestonegroupsForSession({
		path: {
			answersession_id: requested_answersession,
		},
	});

	if (milestoneGroupResponse.error || !milestoneGroupResponse.data) {
		alertStore.showAlert(
			i18n.tr.childData.alertMessageTitle,
			i18n.tr.childData.alertMessageRetrieving,
			true,
			false,
		);
		return null;
	}

	milestoneGroups[requested_answersession] = {};
	for (const m of Object.values(milestoneGroupResponse.data)) {
		milestoneGroups[requested_answersession][m.id] = m;
	}

	const responseFeedback = await getSummaryFeedbackForAnswersession({
		path: {
			answersession_id: requested_answersession,
		},
	});

	if (responseFeedback.error || !responseFeedback.data) {
		alertStore.showAlert(
			i18n.tr.childData.alertMessageTitle,
			i18n.tr.childData.alertMessageRetrieving,
			true,
			false,
		);
		return null;
	}

	return responseFeedback.data;
}

/**
 * load the detailed feedback from the database for the child, i.e., the feedback on the milestones themselves, not just the groups.
 * @param {number} requested_answersession - Answersessionkey for which we want to load the summary feedback
 * @return {Promise<Record<number, Record<number, number>> | null>} The detailed feedback for the requested answersession
 */
async function loadDetailedFeedbackFor(
	requested_answersession: number,
): Promise<Record<number, Record<number, number>> | null> {
	if (requested_answersession in detailed) {
		return detailed[requested_answersession];
	}

	const response = await getDetailedFeedbackForAnswersession({
		path: {
			answersession_id: requested_answersession,
		},
	});

	if (response.error || !response.data) {
		alertStore.showAlert(
			i18n.tr.childData.alertMessageTitle,
			i18n.tr.childData.alertMessageRetrieving,
			true,
			false,
		);
		return null;
	}

	let res = {} as Record<number, Record<number, number>>;

	// only show milestones with negative feedback
	for (const [mid, milestones] of Object.entries(response.data)) {
		res[Number(mid)] = {} as Record<number, number>;
		for (const [ms_id, ms_score] of Object.entries(milestones)) {
			if (ms_score <= 0 && ms_score !== -2) {
				res[Number(mid)][Number(ms_id)] = Number(ms_score);
			}
		}
	}

	return res;
}

/**
 * Load the data and get everything ready to render the page
 * @return Whether feedback was loaded successfully.
 */
async function loadData(aid: number | null): Promise<boolean> {
	if (aid === null) {
		return false;
	}

	const summary_ = await loadSummaryFeedbackFor(aid);
	if (summary_ === null) {
		alertMessage = i18n.tr.milestone.feedbackLoadingSummaryError;
		alertStore.showAlert(
			i18n.tr.childData.alertMessageTitle,
			alertMessage,
			true,
		);
		return false;
	}
	summary[aid] = summary_;

	const detailed_ = await loadDetailedFeedbackFor(aid);
	if (detailed_ === null) {
		alertMessage = i18n.tr.milestone.feedbackLoadingError;
		alertStore.showAlert(
			i18n.tr.childData.alertMessageTitle,
			alertMessage,
			true,
		);
		return false;
	}
	detailed[aid] = detailed_;
	return true;
}

/**
 * Function for formatting a given datetime string into a more readable format.
 * @param {string} date - The date to format.
 * @return {string} The formatted date: day - month - year
 */
function formatDate(date: string): string {
	const dateObj = new Date(date);
	return [
		dateObj.getDate(),
		dateObj.getMonth() + 1,
		dateObj.getFullYear(),
	].join("-");
}

/**
 * Generate a printable report from the feedback by concatenating all the feedbacks into a single formatted string.
 * @return { Promise<string | null>} Report as a single string or null if error
 */
async function generateReport(): Promise<string | null> {
	// load all data again
	const responseAnswerSessions = await getCompletedMilestoneAnswerSessions({
		path: { child_id: currentChild.id as number },
	});

	if (responseAnswerSessions.error || !responseAnswerSessions.data) {
		alertMessage = i18n.tr.childData.alertMessageRetrieving;
		alertStore.showAlert(
			i18n.tr.childData.alertMessageTitle,
			alertMessage,
			true,
		);
		return null;
	}

	const allAnswerSessions = responseAnswerSessions.data;

	// await everything being loaded, then generate the report
	const report = await Promise.all(
		Object.keys(allAnswerSessions).map((aid) => loadData(Number(aid))),
	).then((loaded) => {
		if (loaded.some((success) => !success)) {
			return null;
		}
		const allSessionkeys = answerSessionIdsNewestFirst(allAnswerSessions);

		let report = "";
		// add title
		report += `<h1>${i18n.tr.milestone.reportTitle}</h1>\n\n`;
		// add today's date
		report += `${i18n.tr.milestone.date}: ${formatDate(new Date().toISOString())} \n\n`;

		// add name and age of child in the beginning
		report += `${i18n.tr.milestone.child}: ${currentChild.name}\n`;
		report += `${i18n.tr.milestone.born}: ${currentChild.month}/${currentChild.year} \n\n`;

		// iterate over all answersessions with aid:key
		for (let aid of allSessionkeys) {
			const min = overallFeedback(summary[aid]);
			report += `<h2>${i18n.tr.milestone.timeperiod}: ${formatDate(allAnswerSessions[aid].created_at)}</h2> \n`;
			report += `<strong>${i18n.tr.milestone.summaryScore}:</strong> ${min === 1 ? i18n.tr.milestone.recommendOk : min === 0 ? i18n.tr.milestone.recommendWatch : min === -1 ? i18n.tr.milestone.recommendHelp : i18n.tr.milestone.notEnoughDataYet} \n\n`;

			for (let [mid, score] of Object.entries(summary[aid])) {
				// mid : score
				report += `<h3>  ${milestoneGroups[Number(aid)][Number(mid)].text[i18n.locale].title}</h3>`;
				report += `    ${score === 1 ? i18n.tr.milestone.recommendOk : score === 0 ? i18n.tr.milestone.recommendWatch : score === -1 ? i18n.tr.milestone.recommendHelp : i18n.tr.milestone.notEnoughDataYet} \n\n`;

				for (let [ms_id, ms_score] of Object.entries(
					detailed[Number(aid)][mid] ?? {},
				)) {
					// ms_id : ms_score
					report += `    <strong>${
						milestoneGroups[Number(aid)][Number(mid)]?.milestones?.find(
							(element: any) => {
								return element.id === Number(ms_id);
							},
						)?.text[i18n.locale].title
					}:</strong>`;
					report += ` ${ms_score === 1 ? i18n.tr.milestone.recommendOkShort : ms_score === 0 ? i18n.tr.milestone.recommendWatchShort : ms_score === -1 ? i18n.tr.milestone.recommendHelpShort : i18n.tr.milestone.notEnoughDataYet} \n`;
				}
			}

			report += "\n";
		}

		// delete the data again that is not necessary for displaying the page to save memory
		for (let aid of Object.keys(allAnswerSessions)) {
			if (!relevant_sessionkeys.includes(Number(aid))) {
				delete summary[Number(aid)];
				delete detailed[Number(aid)];
				delete milestoneGroups[Number(aid)];
			}
		}
		return report;
	});
	return report;
}

/**
 * Print the report generated by the generateReport function, which is called internally.
 * @return {Promise<void>} Nothing
 */
async function printReport(): Promise<void> {
	// Open during the click so asynchronous data loading does not trigger popup blocking.
	const printWindow = window.open("", "", "height=600,width=800");
	if (printWindow === null) {
		return;
	}
	try {
		const report = await generateReport();
		if (report === null) {
			printWindow.close();
			return;
		}
		const sanitizedReport = DOMPurify.sanitize(`<pre>${report}</pre>`, {
			ALLOWED_TAGS: ["pre", "h1", "h2", "h3", "strong", "br"],
			ALLOWED_ATTR: [],
		});
		printWindow.document.write(sanitizedReport);
		printWindow.document.close();
		printWindow.print();
	} catch (error) {
		printWindow.close();
		console.error("Failed to print feedback report:", error);
		alertStore.showAlert(
			i18n.tr.childData.alertMessageTitle,
			i18n.tr.milestone.feedbackLoadingError,
			true,
		);
	}
}
</script>

<!----------------------------------------------------------------------------->
<!--------------------- Markup section: snippets for page --------------------->
<!----------------------------------------------------------------------------->

<!--Snippet defining how to display the summary evaluation depending on the value retrieved-->
{#snippet summaryEvaluationElement(Symbol: any, color: string, text: string)}
    <Symbol size="xl" class={`transform scale-150 ${color}`} />
    <span class="font-bold p-2 items-center justify-center">{i18n.tr.milestone.summaryScore}</span>
    <span class="font-normal p-2 items-center justify-center">{text}</span>
{/snippet}

<!--Snippet that shows the evaluation for the whole answersession: uses the minimum of the milestonegroup currently-->
{#snippet summaryEvaluation(aid: number)}
    {@const overall = overallFeedback(summary[aid])}
    <!-- summary is set to the minimum reached evaluation to draw attention to them, ignoring groups with not enough data.-->
    <div class="flex flex-col md:flex-row gap-2 items-center justify-center w-full text-gray-700 dark:text-gray-200 m-2 p-2 mb-4 pb-4 text-sm md:text-base">
        {#if overall === 1}
            {@render summaryEvaluationElement(CheckCircleSolid, "text-feedback-0", i18n.tr.milestone.recommendOk)}
        {:else if overall === 0}
            {@render summaryEvaluationElement(QuestionCircleSolid, "text-feedback-1", i18n.tr.milestone.recommendWatch)}
        {:else if overall === -1}
            {@render summaryEvaluationElement(ExclamationCircleSolid, "text-feedback-2", i18n.tr.milestone.recommendHelp)}
        {:else}
            {@render summaryEvaluationElement(CircleMinusSolid, "text-gray-500 dark:text-gray-400", i18n.tr.milestone.notEnoughDataYet)}
        {/if}
    </div>
    <Hr class="w-full my-1"/>
{/snippet}

<!--Snippet defining how to render detailed milestone feedback with help button-->
{#snippet milestoneHelpButton(milestone_or_group: MilestonePublic | undefined)}
	<span class =  "flex w-full m-2 p-2 justify-center" >
		<Button id="b1" onclick={()=>{
			showHelp= true;
		}}>{i18n.tr.milestone.help}</Button>
		<Modal class="p-2 max-w-164" title={i18n.tr.milestone.help} bind:open={showHelp}>
			{milestone_or_group?.text[i18n.locale].help}
		</Modal>
	</span>
{/snippet}

<!--element of the detailed evaluation which shows how the child fared in each milestonegroup-->
{#snippet evaluationElement(Symbol: any, milestone_or_group: MilestonePublic | MilestoneGroupPublic | undefined, color: string, isMilestone: boolean = false)}
    <div class="flex flex-col items-center justify-center p-2 w-full">
        {#if !isMilestone}
        <div class="flex justify-center w-full mb-2">
            <Symbol size="xl" class={`${color}`} />
        </div>
        {/if}
        {#if color !== "gray"}
			<div class = {`font-bold ${isMilestone? "text-white dark:text-white": ""}`} >
				{milestone_or_group?.text[i18n.locale].title}
			</div>
        {/if}
    </div>
{/snippet}

<!--Snippet defining how the evaluation for each milestonegroup is shown. 'grade' is the evaluation we get from the backend-->
{#snippet evaluation( milestone_or_group: MilestonePublic | MilestoneGroupPublic | undefined, grade: number, isMilestone: boolean,)}
    <div class={`rounded-lg gap-2 justify-center p-2 pt-0 pb-0 m-2 flex flex-col text-sm text-white bg-milestone-600`}>
        {#if grade === 1}
            {@render evaluationElement(CheckCircleSolid, milestone_or_group, "text-feedback-0", isMilestone)}
        {:else if grade === 0}
            {@render evaluationElement(QuestionCircleSolid, milestone_or_group, "text-feedback-1", isMilestone)}
            {#if isMilestone}
                {@render milestoneHelpButton(milestone_or_group as MilestonePublic)}
            {/if}
        {:else if grade === -1}
            {@render evaluationElement(ExclamationCircleSolid, milestone_or_group, "text-feedback-2", isMilestone)}
            {#if isMilestone}
                {@render milestoneHelpButton(milestone_or_group as MilestonePublic)}
            {/if}
        {:else }
            {@render evaluationElement(CircleMinusSolid, milestone_or_group, "text-white", isMilestone)}
        {/if}
    </div>
{/snippet}

<!-- Individual element in the main tabs component of the page: Accordion display of milestone group feedback with detailed feedback for suboptimal milestones available on click -->
{#snippet milestoneGroupsEval(aid: number)}
    {#if !adminSettings.hide_milestone_group_feedback}
        <Accordion class="grid grid-cols-1 sm:grid-cols-1 lg:grid-cols-2 gap-4">
            {#each Object.entries(summary[aid]) as [mid, score]}
                {@const group = milestoneGroups[aid][Number(mid)]}
                {@const groupDetails = Object.entries(detailed[aid][mid] ?? {})}
                <div class="flex flex-col">
                    {#if adminSettings.hide_milestone_feedback || groupDetails.length === 0}
                        <div class="flex flex-col rounded-lg text-white dark:text-white bg-milestone-800 dark:bg-milestone-800 items-center justify-between w-full font-medium text-left p-1">
                            <div class="items-center flex justify-center py-1">
                                {@render evaluation(group, score as number, false)}
                            </div>
                        </div>
                    {:else}
                        <!-- Show full accordion with milestone details -->
                        <AccordionItem
                                classes={{
                                    active: "flex flex-col rounded-lg text-white dark:text-white bg-milestone-700 dark:bg-milestone-700 hover:bg-milestone-600 dark:hover:bg-milestone-600 items-center justify-between w-full font-medium text-left p-1",
                                    inactive: "flex flex-col rounded-lg text-white dark:text-white bg-milestone-800 dark:bg-milestone-800 hover:bg-milestone-700 dark:hover:bg-milestone-700 items-center justify-between w-full font-medium text-left p-1",
                                }}
                        >
                            {#snippet header()}
                            <span class="items-center flex justify-center py-1">
                                {@render evaluation(group, score as number, false)}
                            </span>
                            {/snippet}
                            {#each groupDetails as [ms_id, ms_score]}
                                {@render evaluation(
                                    group?.milestones.find((milestone) => milestone.id === Number(ms_id)),
                                    Number(ms_score),
                                    true
                                )}
                                <Hr class="w-full my-1"/>
                            {/each}
                        </AccordionItem>
                    {/if}
                </div>
            {/each}
        </Accordion>
    {/if}
{/snippet}

<!-- Tab shown in front of the answer sessions if there is no answer session or the latest one is too old to count as current -->
{#snippet noCurrentFeedback(text: string)}
    <TabItem              activeClass="font-bold m-1 p-2 w-full group-first:rounded-s-lg group-last:rounded-e-lg text-white dark:text-white bg-additional-color-600 dark:bg-additional-color-600"
             inactiveClass="font-bold m-1 p-2 w-full group-first:rounded-s-lg group-last:rounded-e-lg text-white dark:text-white bg-additional-color-500 dark:bg-additional-color-500 hover:bg-additional-color-400 dark:hover:bg-additional-color-600 border-additional-color-600 dark:border-additional-color-600"
             title={i18n.tr.milestone.current}
             open={true}
    >
        <div class="flex flex-col items-center justify-center w-full text-gray-700 dark:text-gray-200 m-2 p-2 mb-4 pb-4 space-y-4 text-sm md:text-base">
            <CircleMinusSolid size="xl" class="transform scale-150 text-gray-500 dark:text-gray-400" />
            <p class="text-center">{text}</p>
            <Button class={buttonClasses.primary} onclick={() => goto("/userLand/milestone/group")}>
                <FlagOutline size="md" />
                {i18n.tr.childData.nextButtonLabel}
            </Button>
        </div>
    </TabItem>
{/snippet}

<!-- Legend: a grid view with symbol | shorthand(bold) | explanation  on larger screens and | symbol | shorthand on smaller screens -->
{#snippet legend()}
    <div class="m-2 w-full text-gray-700 dark:text-gray-200 mb-4 pb-4">
        <p class="mb-4 pb-4 text-sm md:text-base">{i18n.tr.milestone.feedbackExplanation}</p>
        <div class ="grid grid-cols-[auto_1fr_2fr] gap-4">
            {#each milestonePresentation as milestone}
                <div class="flex justify-center">
                    <milestone.icon size="xl" class={milestone.class} />
                </div>
                <span class="font-bold text-sm md:text-base">{milestone.short}</span>
                <span class="hidden sm:block text-sm md:text-base">{milestone.text}</span>
                <div class="col-span-3">
                    <Hr class="w-full my-1" />
                </div>
            {/each}
        </div>
    </div>
{/snippet}

<!-- Middle part of the page with a buttton that enables the explanation modal for the feedback, and a heading that tells people what they can do next -->
{#snippet explanationModal()}
    <div class=" flex flex-col md:flex-row items-center text-gray-700 dark:text-gray-200 justify-between m-2 mb-4 pb-4 max-md:gap-2">
        <h5 class="flex flex-auto font-bold text-md md:text-xl m-2 p-2">{i18n.tr.milestone.selectFeedback}</h5>

        <Button type="button" onclick={() => {
			showMoreInfo = true;
		}}
        >{i18n.tr.milestone.moreInfoOnEval}</Button>
    </div>

    <!-- Modal that shows the explanation of the feedback when the above button is clicked -->
    <Modal class="p-2 max-w-164" classes={{ header: "flex justify-between items-center p-4 md:p-5 rounded-t-lg text-gray-700 dark:text-gray-200" }} title={i18n.tr.milestone.info} bind:open={showMoreInfo}>
        <p class ="text-gray-700 dark:text-gray-200 font-medium text-sm md:text-base">{i18n.tr.milestone.feedbackExplanationDetailed}</p>
        <p class ="text-gray-700 dark:text-gray-200 font-medium text-sm md:text-base">{i18n.tr.milestone.feedbackDetailsMilestone}</p>
        <p class ="text-gray-700 dark:text-gray-200 font-medium text-sm md:text-base" >{i18n.tr.milestone.feedbackDetailsEval}</p>
    </Modal>
{/snippet}


<!------------------------------------------------------------------------------------------------->
<!---------------------------------------- Markup section: actual page ---------------------------->
<!------------------------------------------------------------------------------------------------->

<!--topmost navigation element that lets us go back to children overview and child data-->
<Breadcrumbs data={breadcrumbdata} />

{#await Promise.all([sessionPromise, adminSettingsPromise])}
    <!-- show a loading symbol if the data is not yet available-->
    <div class = "flex justify-center items-center space-x-2">
        <Spinner /> <p>{i18n.tr.childData.loadingMessage}</p>
    </div>
{:then}
    <Heading tag="h2" class = "text-xl md:text-4xl text-gray-700 dark:text-gray-200 items-center p-2 m-2 pb-4">{i18n.tr.milestone.feedbackTitle} </Heading>

    {@render legend()}

    {@render explanationModal()}

    <!--Main tabs component that displays the feedback for the milestones and milestonegroups -->
    <Tabs tabStyle="full" class="justify-center flex rounded-lg divide-x rtl:divide-x-reverse divide-gray-200 shadow-xs dark:divide-gray-700">
        <div class="flex flex-col md:flex-row justify-between text-sm md:text-base ">
            {#if !latestSessionIsCurrent}
                {@render noCurrentFeedback(latestSession ? outdatedFeedbackText(latestSession, reviewDeadline) : i18n.tr.milestone.noFeedback)}
            {/if}
            {#each relevant_sessionkeys as aid}
                <TabItem                          activeClass="font-bold m-1 p-2 w-full group-first:rounded-s-lg group-last:rounded-e-lg text-white dark:text-white bg-additional-color-600 dark:bg-additional-color-600"
                         inactiveClass="font-bold m-1 p-2 w-full group-first:rounded-s-lg group-last:rounded-e-lg text-white dark:text-white bg-additional-color-500 dark:bg-additional-color-500 hover:bg-additional-color-400 dark:hover:bg-additional-color-600 border-additional-color-600 dark:border-additional-color-600"
                         title={aid === relevant_sessionkeys[0] && latestSessionIsCurrent ? i18n.tr.milestone.current : formatCompletionDate(answerSessions[aid])}
                         open={aid === relevant_sessionkeys[0] && latestSessionIsCurrent}
                >
                    {#await loadData(aid)}
                        <!-- show a loading symbol if the data is not yet available-->
                        <div class = "flex justify-center items-center space-x-2">
                            <Spinner /> <p>{i18n.tr.childData.loadingMessage}</p>
                        </div>
                    {:then loaded}
                        <!-- render feedback only once the promise has been resolved-->
                        {#if loaded}
                            {@render summaryEvaluation(aid)}
                            {@render milestoneGroupsEval(aid)}
                        {/if}
                    {/await}
                </TabItem>
            {/each}
        </div>
    </Tabs>

    <!--Button to print the report out into pdf or physical copy-->
    {#if !adminSettings.hide_all_feedback && Object.keys(answerSessions).length > 0}
        <div class="flex items-center justify-center w-full m-2 p-2 mb-4 pb-4">
            <Button class={buttonClasses.secondary} onclick={async () => {await printReport();}}>{i18n.tr.milestone.printReport}</Button>
        </div>
    {/if}
{:catch error}
    {alertStore.showAlert(
        i18n.tr.childData.alertMessageTitle,
        `${error.message}`,
        true,
        true
    )}
{/await}
