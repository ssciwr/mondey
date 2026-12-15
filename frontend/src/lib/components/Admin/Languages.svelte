<svelte:options runes={true} />

<script lang="ts">
import type { SelectOptionType } from "flowbite-svelte";
import {
	Select,
	Table,
	TableBody,
	TableBodyCell,
	TableBodyRow,
	TableHead,
	TableHeadCell,
} from "flowbite-svelte";
import ISO6391 from "iso-639-1";
import { createLanguage, deleteLanguage } from "#lib/client/sdk.gen.ts";
import AddButton from "#lib/components/Admin/AddButton.svelte";
import DeleteButton from "#lib/components/Admin/DeleteButton.svelte";
import DeleteModal from "#lib/components/DeleteModal.svelte";
import { i18n } from "#lib/i18n.svelte.ts";

const langItems: SelectOptionType<string>[] = $derived(
	ISO6391.getAllCodes()
		.filter((code) => !i18n.locales.includes(code))
		.map((code) => ({ value: code, name: ISO6391.getNativeName(code) })),
);

let selectedLangId: string = $state("");
let currentLanguageId: string = $state("");
let showDeleteModal: boolean = $state(false);

async function createLanguageAndUpdateLanguages() {
	const { data, error } = await createLanguage({
		body: { id: selectedLangId },
	});
	if (error) {
		console.log(error);
	} else {
		selectedLangId = "";
		await i18n.load();
	}
}

async function deleteLanguageAndUpdateLanguages() {
	const { data, error } = await deleteLanguage({
		path: { language_id: currentLanguageId },
	});
	if (error) {
		console.log(error);
	} else {
		selectedLangId = "";
		await i18n.load();
	}
}
</script>

<h3 class="mb-3 text-xl font-medium text-gray-900 dark:text-white">{i18n.tr.admin.languages}</h3>
<div class="mb-4 grid items-center gap-2 sm:grid-cols-[minmax(0,1fr)_auto]">
	<Select
		items={langItems}
		bind:value={selectedLangId}
		aria-label={i18n.tr.admin.selectLanguage}
		placeholder={i18n.tr.admin.selectLanguage}
	/>
	<AddButton onclick={createLanguageAndUpdateLanguages} disabled={!selectedLangId} />
</div>
<Table class="[&_th]:px-2 [&_td]:px-2">
	<TableHead>
		<TableHeadCell>Code (ISO 639-1)</TableHeadCell>
		<TableHeadCell>Name</TableHeadCell>
		<TableHeadCell>{i18n.tr.admin.actions}</TableHeadCell>
	</TableHead>
	<TableBody>
		{#each i18n.locales as lang_id}
			<TableBodyRow>
				<TableBodyCell>
					{lang_id}
				</TableBodyCell>
				<TableBodyCell>
					{ISO6391.getNativeName(lang_id)}
				</TableBodyCell>
				<TableBodyCell>
					{#if !['de', 'en'].includes(lang_id)}
						<DeleteButton
							onclick={() => {
								currentLanguageId = lang_id;
								showDeleteModal = true;
							}}
						/>
					{/if}
				</TableBodyCell>
			</TableBodyRow>
		{/each}
	</TableBody>
</Table>

<DeleteModal itemName={ISO6391.getNativeName(currentLanguageId)} bind:open={showDeleteModal} onclick={deleteLanguageAndUpdateLanguages}></DeleteModal>
