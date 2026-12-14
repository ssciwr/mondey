<svelte:options runes={true} />

<script lang="ts">
import { goto } from "$app/navigation";
import { page } from "$app/state";
import { Alert, Button, Card, Heading } from "flowbite-svelte";
import { untrack } from "svelte";
import {
	getCurrentUserAnswers,
	getUserDataComplete,
	getUserQuestions,
	updateCurrentUserAnswers,
} from "#lib/client/sdk.gen.ts";
import {
	type GetUserQuestionsResponse,
	type UserAnswerPublic,
} from "#lib/client/types.gen.ts";
import DataInput from "#lib/components/DataInput/DataInput.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { updateView } from "#lib/navigation.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { safeIntendedPath } from "#lib/userData.ts";
import {
	clearHiddenAnswers,
	isQuestionVisible,
	preventDefault,
} from "#lib/util.ts";

async function submitData() {
	saving = true;
	try {
		const response = await updateCurrentUserAnswers({
			body: Object.values(answers),
		});
		if (response.error) {
			throw new Error("Unable to save user answers");
		}

		const { data: complete } = await getUserDataComplete({
			cache: "no-store",
		});
		if (typeof complete !== "boolean") {
			throw new Error("Unable to check user data completion");
		}
		if (!complete) {
			// The questionnaire may have changed since this form was opened.
			promise = setup();
			return;
		}

		needsCompletion = false;
		// the saved answers are already shown: no need to reload them
		editing = false;
		await updateView({ edit: null }, true);
		const intendedPath = page.url.searchParams.get("intendedpath");
		if (intendedPath !== null) {
			await goto(safeIntendedPath(intendedPath, page.url));
		}
	} catch (error) {
		console.error(error);
		alertStore.showAlert(
			i18n.tr.userData.alertMessageTitle,
			i18n.tr.userData.alertMessageError,
			true,
		);
	} finally {
		saving = false;
	}
}

async function setup() {
	const [userQuestions, currentAnswers, completion] = await Promise.all([
		getUserQuestions({ cache: "no-store" }),
		getCurrentUserAnswers({ cache: "no-store" }),
		getUserDataComplete({ cache: "no-store" }),
	]);
	if (
		!userQuestions.data ||
		!currentAnswers.data ||
		typeof completion.data !== "boolean"
	) {
		throw new Error("Unable to load user questions or answers");
	}

	const savedAnswers = new Map(
		currentAnswers.data.map((answer) => [answer.question_id, answer]),
	);
	questionnaire = userQuestions.data;
	answers = Object.fromEntries(
		questionnaire.map(({ id }) => [
			id,
			savedAnswers.get(id) ?? {
				question_id: id,
				answer: "",
				additional_answer: "",
			},
		]),
	);
	needsCompletion = !completion.data;
}

let questionnaire: GetUserQuestionsResponse = $state(
	[] as GetUserQuestionsResponse,
);
let answers: { [k: string]: UserAnswerPublic } = $state({});
let needsCompletion = $state(false);
const disableEdit = $derived(
	!needsCompletion && page.url.searchParams.get("edit") !== "1",
);
let saving = $state(false);
let promise = $state(setup());

// leaving edit mode without saving (e.g. with Back) discards the unsaved changes
let editing = false;
$effect(() => {
	if (!disableEdit) {
		editing = true;
	} else if (editing) {
		editing = false;
		promise = untrack(setup);
	}
});

// clear answers to any dependent questions that are currently hidden, so that
// stale/contradictory answers are not submitted
$effect(() => {
	clearHiddenAnswers(questionnaire, answers);
});

function safeParseJsonList(str: string | null | undefined): any[] {
	if (!str || str === "") {
		return [];
	}
	try {
		return JSON.parse(str);
	} catch (error) {
		console.log(error);
		return [];
	}
}
</script>


<!-- The actual content -->
{#await promise}
    <p>{i18n.tr.userData.loadingMessage}</p>
{:then}
    <div class="container m-1 mx-auto w-full max-w-xl">
        <Card class="container m-1 mx-auto w-full max-w-xl">
            <Heading
                    tag="h3"
                    class="m-1 mb-3 p-1 text-center font-bold tracking-tight text-gray-700 dark:text-gray-400"
            >{i18n.tr.userData.heading}</Heading
            >
            {#if needsCompletion}
                <Alert color="yellow" class="mb-4">{i18n.tr.userData.alertMessageMissing}</Alert>
            {/if}
            <form
                    class="m-1 mx-auto w-full flex-col space-y-6"
                    onsubmit={preventDefault(submitData)}
            >
                {#each questionnaire as element, i}
                    {#if element.text && element.component && isQuestionVisible(element, answers)}
                        <DataInput
                                component={element.component}
                                bind:value={answers[element.id].answer}
                                bind:additionalValue={answers[element.id]
								.additional_answer}
                                label={element.text[i18n.locale]?.question || element.text.de?.question || element.name}
                                textTrigger={element.additional_option}
                                required={element.required}
                                additionalRequired={true}
                                id={`input_${i}`}
                                items={safeParseJsonList(element.text[i18n.locale]?.options_json || element.text.de?.options_json)}
                                disabled={disableEdit}
                        />
                    {/if}
                {/each}
                {#if disableEdit === true}
                    <Button
                            type="button"
                            class="dark:bg-primary-700 w-full bg-primary-700 text-center text-sm text-white hover:bg-primary-800 hover:text-white dark:hover:bg-primary-800"
                            onclick={() => {
								void updateView({ edit: 1 });
							}}
                    >
                        <div class="flex items-center justify-center">
                            {i18n.tr.userData.changeData}
                        </div>
                    </Button>
                {:else}
                    <Button
                            class="dark:bg-primary-700 w-full bg-primary-700 text-center text-sm text-white hover:bg-primary-800 hover:text-white dark:hover:bg-primary-800"
                            disabled={saving}
                            type="submit">{i18n.tr.userData.submitButtonLabel}</Button
                    >
                {/if}
            </form>
        </Card>
    </div>
{:catch}
    <Alert color="red">{i18n.tr.userData.alertMessageError}</Alert>
{/await}
