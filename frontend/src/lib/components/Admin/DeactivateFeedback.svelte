<svelte:options runes={true} />

<script lang="ts">
import { Button, Card, Spinner, Toggle } from "flowbite-svelte";
import { CheckCircleOutline } from "flowbite-svelte-icons";
import { onMount } from "svelte";
import {
	type AdminSettingsPublic,
	getAdminSettings,
	updateAdminSettings,
} from "#lib/client/index.ts";
import { i18n } from "#lib/i18n.svelte.ts";

// the admin settings this component controls: the rest are edited elsewhere
type FeedbackSettings = Pick<
	AdminSettingsPublic,
	| "hide_milestone_feedback"
	| "hide_milestone_group_feedback"
	| "hide_all_feedback"
>;

// State for admin settings
let adminSettings: FeedbackSettings = $state({
	hide_milestone_feedback: false,
	hide_milestone_group_feedback: false,
	hide_all_feedback: false,
});

let loading: boolean = $state(true);
let loadFailed = $state(false);
let saving = $state(false);
let failedUpdate = $state<{
	field: keyof FeedbackSettings;
	value: boolean;
} | null>(null);
let showSuccessMessage: boolean = $state(false);
let successTimeout: NodeJS.Timeout | null = $state(null);

// Load admin settings on component mount
onMount(() => {
	void loadAdminSettings();
	return () => {
		if (successTimeout) clearTimeout(successTimeout);
	};
});

async function loadAdminSettings() {
	loading = true;
	try {
		const { data } = await getAdminSettings({ throwOnError: true });
		adminSettings = data;
		loadFailed = false;
	} catch {
		loadFailed = true;
	} finally {
		loading = false;
	}
}

async function updateSettings(field: keyof FeedbackSettings, value: boolean) {
	if (saving) return;
	saving = true;
	showSuccessMessage = false;
	failedUpdate = null;
	const previous = adminSettings[field];
	adminSettings[field] = value;
	try {
		const { data } = await updateAdminSettings({
			body: { [field]: value },
			throwOnError: true,
		});
		adminSettings = data;
		showSuccessMessage = true;

		if (successTimeout) {
			clearTimeout(successTimeout);
		}
		successTimeout = setTimeout(() => {
			showSuccessMessage = false;
		}, 3000);
	} catch {
		adminSettings[field] = previous;
		failedUpdate = { field, value };
	} finally {
		saving = false;
	}
}
</script>

{#snippet setting(field: keyof FeedbackSettings, label: string)}
    {@const dependent = field !== "hide_all_feedback"}
    {@const hidden = dependent && adminSettings.hide_all_feedback}
    {@const id = field.replaceAll("_", "-")}
    <div class="flex items-center justify-between gap-3">
        <label for={id} class="text-sm font-medium text-gray-900 dark:text-white">{label}</label>
        <Toggle {id} checked={hidden || adminSettings[field]} disabled={saving || hidden}
            onchange={(e) => updateSettings(field, (e.target as HTMLInputElement).checked)} />
    </div>
{/snippet}

<h3 class="mb-3 text-xl font-medium text-gray-900 dark:text-white">{i18n.tr.admin.feedbackConfiguration}</h3>

{#if loading}
    <Spinner />
{:else if loadFailed}
    <div role="alert" class="flex flex-wrap items-center gap-3 text-red-800 dark:text-red-300">
        {i18n.tr.admin.feedbackLoadError}
        <Button color="alternative" onclick={loadAdminSettings}>{i18n.tr.admin.userRetry}</Button>
    </div>
{:else}
    <Card class="max-w-lg">
        {@render setting("hide_all_feedback", i18n.tr.admin.hideAllFeedback)}
        <div class="mt-4 space-y-4 border-s-2 border-gray-200 ps-4 dark:border-gray-600">
            {@render setting("hide_milestone_feedback", i18n.tr.admin.hideMilestoneFeedback)}
            {@render setting("hide_milestone_group_feedback", i18n.tr.admin.hideMilestoneGroupFeedback)}
        </div>
        {#if failedUpdate}
            {@const retry = failedUpdate}
            <div role="alert" class="mt-4 flex flex-wrap items-center gap-3 text-red-800 dark:text-red-300">
                {i18n.tr.admin.unableToSave}
                <Button color="alternative" onclick={() => updateSettings(retry.field, retry.value)}>{i18n.tr.admin.userRetry}</Button>
            </div>
        {/if}

        {#if showSuccessMessage}
            <div class="mt-4 p-3 text-green-800 bg-green-100 rounded-lg border border-green-200 dark:bg-green-900 dark:text-green-300 dark:border-green-800">
                <div class="flex items-center">
                    <CheckCircleOutline class="w-4 h-4 mr-2" />
                    <span class="text-sm font-medium">{i18n.tr.admin.feedbackConfigurationNote}</span>
                </div>
            </div>
        {/if}
    </Card>
{/if}
