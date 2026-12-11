<svelte:options runes={true} />

<script lang="ts">
import { goto } from "$app/navigation";
import { Button, Card, Heading, Spinner, Tooltip } from "flowbite-svelte";
import {
	ChartLineUpOutline,
	CheckCircleOutline,
	ClipboardCheckOutline,
	EditOutline,
	FlagOutline,
	GridPlusSolid,
	UserSettingsOutline,
} from "flowbite-svelte-icons";
import { onMount } from "svelte";
import { buttonClasses } from "#lib/buttonClasses.ts";
import {
	type ChildAnswerPublic,
	type ChildCreate,
	type ChildUpdate,
	type ErrorModel,
	type GetChildQuestionsResponse,
	createChild,
	deleteChildImage,
	getAdminSettings,
	getChild,
	getChildImage,
	getChildQuestions,
	getChildren,
	getCurrentChildAnswers,
	updateChild,
	updateCurrentChildAnswers,
	uploadChildImage,
} from "#lib/client/index.ts";
import DeleteButton from "#lib/components/Admin/DeleteButton.svelte";
import EditButton from "#lib/components/Admin/EditButton.svelte";
import ShareButton from "#lib/components/Admin/ShareButton.svelte";
import ChildDeleteModal from "#lib/components/ChildDeleteModal.svelte";
import ChildSharingModal from "#lib/components/ChildSharingModal.svelte";
import DataInput from "#lib/components/DataInput/DataInput.svelte";
import Breadcrumbs from "#lib/components/Navigation/Breadcrumbs.svelte";
import { displayChildImages } from "#lib/features.ts";
import { i18n } from "#lib/i18n.svelte.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { currentChild } from "#lib/stores/childrenStore.svelte.ts";
import { contentStore } from "#lib/stores/contentStore.svelte.ts";
import { translationIds } from "#lib/translations.ts";
import {
	clearHiddenAnswers,
	formatLocalizedDate,
	isQuestionVisible,
	preventDefault,
} from "#lib/util.ts";
// questions and answers about child that are not part of the child object
let questionnaire: GetChildQuestionsResponse = $state(
	[] as GetChildQuestionsResponse,
);
let answers: { [k: number]: ChildAnswerPublic } = $state({});
let adminSettings = $state({ hide_all_feedback: false });
// the deadline of the child's open observation round (Bestandsaufnahme), if it has one
let openRoundDeadline = $state<Date | null>(null);

// data for the child object
let {
	name = $bindable(null),
	image = $bindable(null),
	color = $bindable("#ffffff"),
	birthyear = $bindable(null),
	birthmonth = $bindable(null),
}: {
	name: string | null | undefined;
	image: File | null;
	color: string | null | undefined;
	birthyear: number | null;
	birthmonth: number | null;
} = $props();

// functionality
let disableEdit: boolean = $state(false);
let disableImageDelete: boolean = $state(false);
let imageDeleted: boolean = $state(false);
let showShareModal: boolean = $state(false);
let showDeleteModal: boolean = $state(false);
let childLabel = $derived(name ? name : i18n.tr.childData.newChildHeadingLong);
let breadcrumbdata = $derived([
	{
		label: i18n.tr.childData.overviewLabel,
		onclick: () => {
			goto("/userLand/children");
		},
		symbol: GridPlusSolid,
	},
	{
		label: childLabel,
		symbol: UserSettingsOutline,
	},
]);

let promise = $state(setup());

// clear answers to any dependent questions that are currently hidden, so that
// stale/contradictory answers are not submitted
$effect(() => {
	clearHiddenAnswers(questionnaire, answers);
});

onMount(async () => {
	void loadOpenRoundDeadline();
	const response = await getAdminSettings();
	adminSettings = response.data || { hide_all_feedback: false };
});

async function loadOpenRoundDeadline() {
	if (currentChild.id === null) {
		return;
	}
	const { data } = await getChildren();
	const child = data?.find((entry) => entry.id === currentChild.id);
	if (child?.active_answer_session && child.session_remaining_seconds > 0) {
		openRoundDeadline = new Date(
			Date.now() + child.session_remaining_seconds * 1000,
		);
	}
}

function answerMilestones(continuousObservation: boolean) {
	contentStore.continuousObservation = continuousObservation;
	goto("/userLand/milestone/group");
}

async function setup(): Promise<{
	questionnaire: GetChildQuestionsResponse;
	answers: { [k: string]: ChildAnswerPublic };
}> {
	await currentChild.load_data();

	// get questions
	const questions = await getChildQuestions();
	if (questions.error || questions.data === undefined) {
		console.log(
			"Error when getting childquestions: ",
			(questions.error as ErrorModel).detail,
		);
		alertStore.showAlert(
			i18n.tr.childData.alertMessageTitle,
			i18n.tr.childData.alertMessageError,
			true,
		);
	} else {
		questionnaire = questions.data;
	}

	if (currentChild.id !== null) {
		const child = await getChild({ path: { child_id: currentChild.id } });

		if (child.error) {
			console.log("Error when getting child: ", child.error.detail);
			alertStore.showAlert(
				i18n.tr.childData.alertMessageTitle,
				i18n.tr.childData.alertMessageError,
				true,
			);
		} else {
			name = child.data.name ?? null;
			birthyear = child.data.birth_year;
			birthmonth = child.data.birth_month;
			image = null;
			color = child.data.color ?? null;
			if (child.data.has_image) {
				const { data, error } = await getChildImage({
					path: { child_id: currentChild.id },
				});
				if (!error && data) {
					image = data as File;
				}
			}
		}

		// get existing answers
		let currentAnswers = await getCurrentChildAnswers({
			path: {
				child_id: currentChild.id,
			},
		});

		if (currentAnswers?.error || currentAnswers.data === undefined) {
			console.log(
				"Error when getting current answers for child: ",
				currentAnswers.error.detail,
			);
			alertStore.showAlert(
				i18n.tr.childData.alertMessageTitle,
				i18n.tr.childData.alertMessageError,
				true,
			);
		} else {
			answers = currentAnswers.data;
			disableEdit = true;
		}
	}

	// Existing children may have no saved answer for a newly added question.
	for (const question of questionnaire) {
		answers[question.id] ??= {
			question_id: question.id,
			answer: "",
			additional_answer: "",
		};
	}

	return { questionnaire: questionnaire, answers: answers };
}

let birthmonthtext = $derived(
	birthmonth !== null
		? new Date(1980, birthmonth - 1, 1).toLocaleString(i18n.locale, {
				month: "long",
			})
		: "",
);

async function submitChildData(): Promise<boolean> {
	console.log("SubmitChild Data was called.");
	if (currentChild.id === null) {
		// make new child if we don´t have one already
		const new_child = await createChild({
			body: {
				name: name,
				birth_year: birthyear,
				birth_month: birthmonth,
				has_image: image !== null,
				color: image !== null ? null : color,
			} as ChildCreate,
		});

		if (new_child.error) {
			alertStore.showAlert(
				i18n.tr.childData.alertMessageTitle,
				i18n.tr.childData.alertMessageCreate + new_child.error.detail,
				true,
			);
			return false;
		}
		currentChild.id = new_child.data.id;
	} else {
		console.log("updating existing child", currentChild.id);

		// update existing child
		const response = await updateChild({
			body: {
				name: name,
				id: currentChild.id,
				has_image: image !== null && imageDeleted === false,
				color: color,
			} as ChildUpdate,
		});

		if (response.error) {
			alertStore.showAlert(
				i18n.tr.childData.alertMessageTitle,
				`${i18n.tr.childData.alertMessageUpdate} ${response.error.detail}`,
				true,
			);
			return false;
		}
	}

	// send answers to changeable questions
	const response = await updateCurrentChildAnswers({
		body: answers,
		path: {
			child_id: currentChild.id,
		},
	});

	if (response.error) {
		console.log(
			"Error when sending user question answers: ",
			response.error.detail,
		);
		alertStore.showAlert(
			i18n.tr.childData.alertMessageTitle,
			`${i18n.tr.childData.alertMessageError} ${response.error.detail}`,
			true,
		);
		return false;
	}
	return true;
}

async function submitImageData(): Promise<void> {
	if (false === displayChildImages) {
		console.warn("Image upload is manually disabled");
		return;
	}
	if (currentChild.id === null) {
		console.log("no child id, no image to upload");
		alertStore.showAlert(
			i18n.tr.childData.alertMessageTitle,
			i18n.tr.childData.alertMessageError,
			true,
		);
		return;
	}

	if (imageDeleted === true) {
		const response = await deleteChildImage({
			path: {
				child_id: currentChild.id,
			},
		});

		if (response.error) {
			console.log("error during file delete: ", response.error.detail);
			alertStore.showAlert(
				i18n.tr.childData.alertMessageTitle,
				`${i18n.tr.childData.alertMessageUpdate} ${response.error.detail}`,
				true,
			);
			return;
		}
	} else if (image instanceof File && imageDeleted === false) {
		const response = await uploadChildImage({
			body: {
				file: image,
			},
			path: {
				child_id: currentChild.id,
			},
		});

		if (response.error) {
			console.log("error during file upload: ", response.error.detail);
			alertStore.showAlert(
				i18n.tr.childData.alertMessageTitle,
				`${i18n.tr.childData.alertMessageError} ${response.error.detail}`,
				true,
			);
			return;
		}
	} else {
		// DEBUG/TEMPORARY: this should never happen in the final version
		console.log("do nothing with image: ", imageDeleted, image, typeof image);
	}
}

async function submitData(): Promise<void> {
	console.log("Submit data called.");
	// submit child data
	if (!(await submitChildData())) {
		return;
	}

	// handle image data
	await submitImageData();

	// disable all elements to make editing a conscious choice amd go back to childrenGallery
	console.log("submission of child data successful.");
	goto("/userLand/children");
}

// localised months
const monthOptions = Array.from({ length: 12 }, (x, i) => {
	return {
		name: new Date(1980, i, 1).toLocaleString(i18n.locale, { month: "long" }),
		value: i + 1,
	};
});
// years from 2019 up to current year
const yearOptions = Array.from(
	{ length: new Date().getFullYear() - 2018 },
	(x, i) => {
		const year = new Date().getFullYear();
		return { name: year - i, value: year - i };
	},
);
</script>

{#if i18n.locale}
    <Breadcrumbs data={breadcrumbdata} />
    {#await promise}
        <div class = "flex justify-center items-center ">
            <Spinner /> <p>{i18n.tr.childData.loadingMessage}</p>
        </div>
    {:then { questionnaire, answers }}
            <div class="container m-2 mx-auto w-full pb-4">
                <Card class="container m-1 mx-auto w-full max-w-xl">
                    <Heading
                            tag="h3"
                            class="m-1 mb-1 p-1 text-left font-bold tracking-tight text-gray-700 dark:text-gray-400"
                    >{childLabel}
                        {#if currentChild.id !== null && birthmonth !== null && birthyear !== null}
                            <small class="block text-muted">
                                <span class="text-muted">{birthmonthtext} {birthyear}</span>
                            </small>
                        {/if}
                    </Heading
                    >
                    <form
                            class="m-1 mx-auto w-full flex-col space-y-6"
                            onsubmit={preventDefault(submitData)}
                    >
                        {#if false === disableEdit}
                            <DataInput
                                    component="input"
                                    bind:value={name}
                                    label={i18n.tr.childData.childName}
                                    required={true}
                                    placeholder={i18n.tr.childData.pleaseEnter}
                                    disabled={disableEdit}
                                    id="child_name"
                                    kwargs = {{type: "text"}}
                            />

                            {#if currentChild.id === null}
                                <DataInput
                                        component="select"
                                        bind:value={birthmonth}
                                        label={i18n.tr.childData.childBirthMonth}
                                        required={true}
                                        disabled={disableEdit}
                                        id="child_birthmonth"
                                        items={monthOptions}
                                        testid="birthMonth"
                                />

                                <DataInput
                                        component="select"
                                        bind:value={birthyear}
                                        label={i18n.tr.childData.childBirthYear}
                                        required={true}
                                        disabled={disableEdit}
                                        id="child_birthyear"
                                        items={yearOptions}
                                        testid="birthYear"
                                />
                            {/if}

                            <DataInput
                                    component="input"
                                    bind:value={color}
                                    label={i18n.tr.childData.childColor}
                                    required={false}
                                    placeholder={i18n.tr.childData.chooseColor}
                                    disabled={disableEdit}
                                    id="child_color"
                                    kwargs = {{type: "color"}}
                                    componentClass="w-1/4! h-12 rounded-sm"
                            />

                            {#if displayChildImages}
                                <DataInput
                                        component="fileupload"
                                        bind:value={image}
                                        label={image !== null ? i18n.tr.childData.imageOfChildChange : i18n.tr.childData.imageOfChildNew}
                                        required={false}
                                        placeholder={i18n.tr.childData.noFileChosen}
                                        disabled={disableEdit}
                                        id="child_image"
                                        kwargs = {{accept: ".jpg, .jpeg, .png", clearable: true}}
                                />


                                {#if image !== null && disableEdit === false}

                                    <div class="text-center min-w-full">
                                        <div>
                                            <img src={URL.createObjectURL(image)} alt="Child preview" class="w-full max-h-[200px] object-contain" />
                                        </div>
                                        <div>
                                        <DeleteButton onclick={() => {
                                                image = null;
                                                disableImageDelete = true;
                                                imageDeleted = true;
                                        }} />
                                        </div>
                                    </div>
                                {:else if disableImageDelete === true}
                                    <p class="text-center text-sm text-gray-700 dark:text-gray-400 flex items-center justify-center">
                                        <CheckCircleOutline size="lg" color="green"/> {i18n.tr.childData.imageOfChildChangeDelete}
                                    </p>
                                {/if}
                            {/if}
                        {/if}


                        {#if disableEdit}
                        <span>
                                <EditButton onclick={() => {
                                    disableEdit = false;
                                }} />

                            {#if currentChild.id !== null}
                                <ShareButton onclick={() => showShareModal = true} />
                                <DeleteButton onclick={() => showDeleteModal = true} />
                            {/if}
                        </span>
                        {/if}

                        <hr class="mt-6 mb-7.5 border-gray-200" />

                        {#if currentChild.id !== null && disableEdit === true}
                          <!-- one button per line, each as wide as the widest -->
                          <div class="flex w-fit max-w-full flex-col gap-y-4">
                            {#if !adminSettings.hide_all_feedback}
                                    <Button
                                            class={buttonClasses.primary}
                                            onclick={() => {
                                                goto(`/userLand/children/feedback`)
                                            }}>
                                        <ChartLineUpOutline size="md" />
                                        {i18n.tr.childData.feedbackButtonLabel}
                                    </Button>
                            {/if}
                            <Button
                                    class={buttonClasses.primary}
                                    onclick={() => answerMilestones(true)}
                            >
                                <EditOutline size="md" />
                                {i18n.tr.childData.continuousObservationButtonLabel || translationIds.childData.continuousObservationButtonLabel}
                            </Button>
                            <Button
                                    class={buttonClasses.primary}
                                    onclick={() => answerMilestones(false)}
                            >
                                <FlagOutline size="md" />
                                {#if openRoundDeadline}
                                    {(i18n.tr.childData.continueStocktakeButtonLabel || translationIds.childData.continueStocktakeButtonLabel).replace("{deadline}", formatLocalizedDate(openRoundDeadline, i18n.locale))}
                                {:else}
                                    {i18n.tr.childData.stocktakeButtonLabel || translationIds.childData.stocktakeButtonLabel}
                                {/if}
                            </Button>
                          </div>


                        {/if}

                        {#if (disableEdit === false)}
                            {#each questionnaire as element, i}
                                {#if isQuestionVisible(element, answers)}
                                    <DataInput
                                            component={element?.component}
                                            bind:value={answers[element.id].answer}
                                            bind:additionalValue={answers[element.id].additional_answer}
                                            label={element?.text?.[i18n.locale].question}
                                            textTrigger={element.additional_option}
                                            required={element.required}
                                            additionalRequired={true}
                                            id={"input_" + String(i)}
                                            items={element?.text?.[i18n.locale].options_json === ""
                                              ? undefined
                                              : JSON.parse(
                                                  element?.text?.[i18n.locale].options_json ?? '',
                                              )}
                                            disabled={disableEdit}
                                    />
                                {/if}
                            {/each}
                        {/if}
                        {#if disableEdit === false}
                          <div>
                            <Button
                                    class={buttonClasses.primary}
                                    type="submit"
                            >{i18n.tr.childData.submitButtonLabel}</Button
                            >
                          </div>
                        {/if}
                    </form>
                </Card>
                {#if currentChild.id !== null}
                    <ChildSharingModal childId={currentChild.id} bind:open={showShareModal} />
                    <ChildDeleteModal childId={currentChild.id} bind:open={showDeleteModal} />
                {/if}
            </div>
    {:catch error}
        {alertStore.showAlert(i18n.tr.childData.alertMessageTitle, error.message, true, true)}
    {/await}
{:else}
    {alertStore.showAlert(i18n.tr.childData.alertMessageTitle, i18n.tr.childData.alertMessageError, true)}
{/if}
