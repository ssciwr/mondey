<svelte:options runes={true}/>

<script lang="ts">
import { page } from "$app/state";
import {
	Alert,
	Button,
	Card,
	Checkbox,
	Label,
	Select,
	type SelectOptionType,
	Spinner,
	Table,
	TableBody,
	TableBodyCell,
	TableBodyRow,
	TableHead,
	TableHeadCell,
} from "flowbite-svelte";
import {
	ChartPieOutline,
	CheckCircleOutline,
	ChevronDownOutline,
	ExclamationCircleOutline,
	FileImportSolid,
	RefreshOutline,
} from "flowbite-svelte-icons";
import { onMount } from "svelte";
import { buttonClasses } from "#lib/buttonClasses.ts";
import {
	getMilestoneAnswerSessions,
	getResearchGroups,
	getUsers,
	importCsvData,
} from "#lib/client/sdk.gen.ts";
import type { MilestoneAnswerSession } from "#lib/client/types.gen.ts";
import AnswerSessionAnalysisModal from "#lib/components/Admin/AnswerSessionAnalysisModal.svelte";
import RecalculateStatsModal from "#lib/components/Admin/RecalculateStatsModal.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { updateView } from "#lib/navigation.ts";
import { translationIds } from "#lib/translations.ts";

let answer_sessions = $state([] as Array<MilestoneAnswerSession>);
let current_answer_session_id = $state(null as null | number);
let show_analysis_modal = $state(false);
const show_suspicious_only = $derived(
	page.url.searchParams.get("suspicious") !== "0",
);
const show_completed_only = $derived(
	page.url.searchParams.get("completed") !== "0",
);
let show_update_stats_modal = $state(false);
let stats_out_of_date = $state(false);

// CSV Import related states
let dataFile = $state(null as File | null);
let labelsFile = $state(null as File | null);
let useResearchCode = $state(false);
let researchCode = $state("");
let researchCodeOptions = $state([] as SelectOptionType<string>[]);
let dataFileInputRef = $state(null as HTMLInputElement | null);
let labelsFileInputRef = $state(null as HTMLInputElement | null);
let isUploading = $state(false);
let importResult = $state({
	status: "",
	message: "",
	error: false,
	childrenImported: 0,
});
let showImportResult = $state(false);
let successfulImport = $state(false);
let canImport = $derived(
	isCsvFile(dataFile) &&
		isCsvFile(labelsFile) &&
		(!useResearchCode || Boolean(researchCode)) &&
		!isUploading,
);

async function onStatsRecalculated() {
	stats_out_of_date = false;
	await refreshMilestoneAnswerSessions();
}

async function refreshMilestoneAnswerSessions() {
	const { data, error } = await getMilestoneAnswerSessions();
	if (error || !data) {
		console.log(error);
	} else {
		answer_sessions = data;
	}
}

async function refreshResearchGroups() {
	const [researchGroupsResponse, usersResponse] = await Promise.all([
		getResearchGroups(),
		getUsers(),
	]);
	if (
		researchGroupsResponse.error ||
		!researchGroupsResponse.data ||
		usersResponse.error ||
		!usersResponse.data
	) {
		console.log(researchGroupsResponse.error || usersResponse.error);
		return;
	}
	const researcherEmails = new Map(
		usersResponse.data
			.filter((user) => user.is_researcher && user.research_group_id > 0)
			.map((user) => [user.research_group_id, user.email]),
	);
	researchCodeOptions = researchGroupsResponse.data.map(({ id }) => {
		const email = researcherEmails.get(id);
		return {
			value: String(id),
			name: email ? `${id} (${email})` : String(id),
		};
	});
}

async function answerSessionAnalysisModalCallback() {
	stats_out_of_date = true;
	await refreshMilestoneAnswerSessions();
}

function isCsvFile(file: File | null): file is File {
	return file?.name.toLowerCase().endsWith(".csv") ?? false;
}

function selectedCsvFile(event: Event): File | null {
	const input = event.currentTarget as HTMLInputElement;
	const file = input.files?.[0] ?? null;
	if (!isCsvFile(file)) {
		input.value = "";
		return null;
	}
	return file;
}

function handleDataFileChange(event: Event) {
	dataFile = selectedCsvFile(event);
}

function handleLabelsFileChange(event: Event) {
	labelsFile = selectedCsvFile(event);
}

async function handleImport() {
	if (!canImport || !dataFile || !labelsFile) return;

	isUploading = true;
	showImportResult = false;

	try {
		const { data, error } = await importCsvData({
			body: {
				additional_data_file: dataFile,
				labels_file: labelsFile,
				research_group_id:
					useResearchCode && researchCode ? Number(researchCode) : undefined,
			},
		});

		if (error) {
			console.error(error);
			importResult = {
				status: "error",
				message: i18n.tr.admin.importFailed,
				error: true,
				childrenImported: 0,
			};
			cancelImport();
		} else if (data?.children_imported === 0) {
			importResult = {
				status: "error",
				message: i18n.tr.admin.emptyImport,
				error: true,
				childrenImported: 0,
			};
			cancelImport();
		} else {
			importResult = {
				status: "success",
				message: i18n.tr.admin.importSuccessful,
				error: false,
				childrenImported: data?.children_imported || 0,
			};
			// Reset file inputs
			if (dataFileInputRef) dataFileInputRef.value = "";
			if (labelsFileInputRef) labelsFileInputRef.value = "";
			dataFile = null;
			labelsFile = null;
			useResearchCode = false;
			researchCode = "";
			successfulImport = true;
			// Refresh data as it might have changed
			stats_out_of_date = true;
			await refreshMilestoneAnswerSessions();
		}
	} catch (e) {
		console.error(e);
		importResult = {
			status: "error",
			message:
				(e instanceof Error ? e.message : "") || i18n.tr.admin.importFailed,
			error: true,
			childrenImported: 0,
		};
		cancelImport();
		console.log("Cancelled import..");
	} finally {
		isUploading = false;
		showImportResult = true;
	}
}

function cancelImport() {
	if (dataFileInputRef) dataFileInputRef.value = "";
	if (labelsFileInputRef) labelsFileInputRef.value = "";
	dataFile = null;
	labelsFile = null;
	useResearchCode = false;
	researchCode = "";
}

function boolToStr(bool: boolean): string {
	return bool ? i18n.tr.admin.yes : i18n.tr.admin.no;
}

function isSuspicious(state: string | undefined): boolean {
	return state === "suspicious" || state === "admin_suspicious";
}

function sessionStatus(state: string | undefined) {
	const labels = i18n.tr.admin;
	if (!state || state === "unknown") return labels.sessionUnchecked;
	const status = isSuspicious(state) ? labels.suspicious : labels.notSuspicious;
	const source = state.startsWith("admin_")
		? labels.sessionManual
		: labels.sessionAutomatic;
	return `${status} (${source})`;
}

onMount(refreshMilestoneAnswerSessions);
</script>

<Card class="my-5 w-full" size="xl">
    <h3 class="mb-3 text-xl font-medium text-gray-900 dark:text-white">
        {i18n.tr.admin.milestoneAnswerSessions}
    </h3>
    {#if stats_out_of_date}
        <Alert color="red">{i18n.tr.admin.statisticsNeedUpdating}</Alert>
    {/if}
    <div class="grid sm:justify-items-start my-3">
        <Button onclick={() => {show_update_stats_modal = true;}} data-testid="fullStatsUpdate">
            <RefreshOutline class="me-2 h-5 w-5"/>{i18n.tr.admin.recalculateAllStatistics}
        </Button>
    </div>
    <p class="text-sm text-gray-700 dark:text-gray-300">{i18n.tr.admin.suspiciousSessionNote}</p>
    <div class="my-4 flex flex-wrap gap-3">
        <Checkbox checked={show_suspicious_only} onchange={() => updateView({ suspicious: show_suspicious_only ? 0 : null }, true)}>
            {i18n.tr.admin.showSuspiciousOnly}
        </Checkbox>
        <Checkbox checked={show_completed_only} onchange={() => updateView({ completed: show_completed_only ? 0 : null }, true)}>
            {i18n.tr.admin.showCompletedOnly}
        </Checkbox>
    </div>
    <Table classes={{ div: "max-h-[60vh] overflow-auto" }} class="w-full [&_th]:px-3 [&_td]:px-3">
        <TableHead class="sticky top-0 z-20 text-gray-800 dark:text-gray-100">
            <TableHeadCell class="sticky left-0 z-10 max-sm:px-2 bg-gray-100 dark:bg-gray-700">ID</TableHeadCell>
            <TableHeadCell>{i18n.tr.admin.date}</TableHeadCell>
            <TableHeadCell>{i18n.tr.admin.completed}</TableHeadCell>
            <TableHeadCell>{i18n.tr.admin.includedInStatistics}</TableHeadCell>
            <TableHeadCell>{i18n.tr.admin.sessionStatus}</TableHeadCell>
            <TableHeadCell>{i18n.tr.admin.actions}</TableHeadCell>
        </TableHead>
        <TableBody>
            {#each answer_sessions as answer_session (answer_session.id)}
                {#if (!show_suspicious_only || isSuspicious(answer_session.suspicious_state)) && (!show_completed_only || answer_session.completed)}
                    {@const flagged = isSuspicious(answer_session.suspicious_state)}
                    <TableBodyRow class="text-gray-800 dark:text-gray-100">
                        <TableBodyCell class="sticky left-0 z-10 max-sm:px-2 bg-white dark:bg-gray-800">
                            {answer_session.id}
                        </TableBodyCell>
                        <TableBodyCell>
                            {answer_session.created_at ? new Date(answer_session.created_at).toLocaleDateString(i18n.locale) : '—'}
                        </TableBodyCell>
                        <TableBodyCell>
                            {boolToStr(answer_session.completed)}
                        </TableBodyCell>
                        <TableBodyCell>
                            {boolToStr(answer_session.included_in_statistics)}
                        </TableBodyCell>
                        <TableBodyCell class="min-w-36 whitespace-normal">
                            <span class={flagged ? "inline-flex items-center gap-1.5 rounded-md bg-rose-100 px-2 py-1 font-medium text-rose-900 dark:bg-rose-950 dark:text-rose-200" : ""}>
                                {#if flagged}<ExclamationCircleOutline class="shrink-0" size="sm" />{/if}
                                {sessionStatus(answer_session.suspicious_state)}
                            </span>
                        </TableBodyCell>
                        <TableBodyCell>
                            <Button onclick={() => {
                                if (answer_session.id) {
                                    current_answer_session_id = answer_session.id;
                                    show_analysis_modal = true;
                                }
                            }} data-testid={`analyze-${answer_session.id}`}>
                                <ChartPieOutline class="me-2 h-5 w-5"/>{i18n.tr.admin.analyze}
                            </Button>
                        </TableBodyCell>
                    </TableBodyRow>
                {/if}
            {/each}
        </TableBody>
    </Table>
</Card>

<Card class="my-5 w-full p-0 sm:p-0" size="xl">
    <details class="group" ontoggle={(event) => {
        if (event.currentTarget.open && !researchCodeOptions.length) void refreshResearchGroups();
    }}>
        <summary class="flex cursor-pointer items-center gap-3 rounded-lg p-5 text-lg font-medium text-gray-900 hover:bg-gray-50 dark:text-white dark:hover:bg-gray-700">
            <FileImportSolid class="size-5 text-primary-800 dark:text-primary-200" />
            {i18n.tr.admin.importData} (CSV)
            <ChevronDownOutline class="ms-auto size-5 group-open:rotate-180" />
        </summary>
        <div class="space-y-4 px-5 pb-5">
            {#if successfulImport}
                <Alert color="green">
                    <CheckCircleOutline class="inline" />&nbsp;
                    {#if importResult.childrenImported > 0}
                        {importResult.childrenImported} {i18n.tr.admin.importSuccessfulChildren}
                    {:else}
                        {i18n.tr.admin.importSuccessful}
                    {/if}
                </Alert>
            {:else}
                <div class="space-y-4">
                    <p>{i18n.tr.admin.selectFileToImport}</p>

                    <!-- Data File Upload -->
                    <div>
                        <label id="data-csv-label" for="data-csv-file-input" class="block mb-2 text-sm font-medium text-gray-900 dark:text-gray-300">
                            {i18n.tr.admin.dataCsvFile || translationIds.admin.dataCsvFile}
                        </label>
                        <div class="flex items-center space-x-2">
                            <Button
                                    class={`${buttonClasses.primary} max-sm:min-w-0 max-sm:flex-1 wrap-anywhere`}
                                    disabled={isUploading}
                                    onclick={() => dataFileInputRef?.click()}
                                    aria-describedby="data-csv-label"
                            >
                                <FileImportSolid />
                                {dataFile ? dataFile.name : i18n.tr.admin.chooseDataFile || translationIds.admin.chooseDataFile}
                            </Button>
                            <input
                                    type="file"
                                    accept=".csv"
                                    bind:this={dataFileInputRef}
                                    id="data-csv-file-input"
                                    onchange={handleDataFileChange}
                                    disabled={isUploading}
                                    data-testid="data-csv-file-input"
                                    class="hidden"
                            />
                            {#if dataFile}
                                <CheckCircleOutline class="text-green-500" />
                            {/if}
                        </div>
                    </div>

                    <!-- Labels File Upload -->
                    <div>
                        <label id="labels-csv-label" for="labels-csv-file-input" class="block mb-2 text-sm font-medium text-gray-900 dark:text-gray-300">
                            {i18n.tr.admin.labelsCsvFile || translationIds.admin.labelsCsvFile}
                        </label>
                        <div class="flex items-center space-x-2">
                            <Button
                                    class={`${buttonClasses.primary} max-sm:min-w-0 max-sm:flex-1 wrap-anywhere`}
                                    disabled={isUploading}
                                    onclick={() => labelsFileInputRef?.click()}
                                    aria-describedby="labels-csv-label"
                            >
                                <FileImportSolid />
                                {labelsFile ? labelsFile.name : i18n.tr.admin.chooseLabelsFile || translationIds.admin.chooseLabelsFile}
                            </Button>
                            <input
                                    type="file"
                                    accept=".csv"
                                    bind:this={labelsFileInputRef}
                                    id="labels-csv-file-input"
                                    onchange={handleLabelsFileChange}
                                    disabled={isUploading}
                                    data-testid="labels-csv-file-input"
                                    class="hidden"
                            />
                            {#if labelsFile}
                                <CheckCircleOutline class="text-green-500" />
                            {/if}
                        </div>
                    </div>

                    <div>
                        <Checkbox
                            bind:checked={useResearchCode}
                            disabled={researchCodeOptions.length === 0}
                            onchange={() => { if (!useResearchCode) researchCode = ''; }}
                        >
                            {i18n.tr.registration.researchCode}
                        </Checkbox>
                        <Label class="mt-2 block">
                            <Select
                                items={researchCodeOptions}
                                bind:value={researchCode}
                                disabled={!useResearchCode}
                                placeholder={i18n.tr.registration.selectPlaceholder}
                                data-testid="import-research-code-select"
                            />
                        </Label>
                    </div>

                    <Button
                        class={`${buttonClasses.primary} max-sm:min-w-0 max-sm:flex-1 wrap-anywhere`}
                        onclick={handleImport}
                        disabled={!canImport}
                        data-testid="import-data-button"
                    >
                        <FileImportSolid class="me-2 h-5 w-5" />
                        {i18n.tr.admin.importData}
                    </Button>

                    {#if (dataFile && !labelsFile) || (!dataFile && labelsFile)}
                        <Alert color="yellow">
                            <ExclamationCircleOutline class="inline" />&nbsp;{i18n.tr.admin.needToUploadBothFiles}
                        </Alert>
                    {/if}
                </div>
            {/if}

            {#if isUploading}
                <div class="flex items-center space-x-2">
                    <Spinner size="6" class="text-blue-600"/>
                    <span>{i18n.tr.admin.uploading}</span>
                </div>
            {/if}

            {#if showImportResult && importResult.error}
                <div>
                    <Alert color="red" dismissable>
                        {i18n.tr.admin.importFailed}
                    </Alert>
                </div>
            {/if}
        </div>
    </details>
</Card>

{#key current_answer_session_id}
    <AnswerSessionAnalysisModal answer_session_id={current_answer_session_id} bind:open={show_analysis_modal}
                                callback={answerSessionAnalysisModalCallback}/>
{/key}

<RecalculateStatsModal bind:open={show_update_stats_modal} oncompleted={onStatsRecalculated}/>
