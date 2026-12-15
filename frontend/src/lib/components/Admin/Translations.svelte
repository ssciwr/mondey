<svelte:options runes={true} />

<script lang="ts">
import { Accordion, AccordionItem, Button, Search } from "flowbite-svelte";
import { onMount } from "svelte";
import { updateI18N } from "#lib/client/sdk.gen.ts";
import EditTranslationModal from "#lib/components/Admin/EditTranslationModal.svelte";
import InputAutoTranslate from "#lib/components/Admin/InputAutoTranslate.svelte";
import SaveButton from "#lib/components/Admin/SaveButton.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import type { TranslationSections } from "#lib/i18n.svelte.ts";
import { translationIds } from "#lib/translations.ts";

let translations: Record<string, TranslationSections> = $state({});

let missing_translations: Array<string> = $state([] as Array<string>);
let open_edit_translation_modal = $state(false);
let saveFailed = $state(false);
let loaded = $state(false);

const entries = Object.entries(translationIds).flatMap(([section, items]) =>
	Object.keys(items).map((key) => ({
		section,
		key,
		path: `${section}.${key}`,
	})),
);
const batchSize = 25;
let resultLimit = $state(batchSize);
let search = $state("");
let matches = $state.raw<typeof entries>([]);

// Refilter on a search change or reload. Editing a match must not remove
// the field under the cursor as soon as its text changes.
function searchTranslations(value: string) {
	search = value;
	resultLimit = batchSize;
	const query = value.trim().toLowerCase();
	matches = query
		? entries.filter(
				({ section, key, path }) =>
					path.toLowerCase().includes(query) ||
					i18n.locales.some((lang) =>
						translations[lang][section][key].toLowerCase().includes(query),
					),
			)
		: [];
}

async function getTranslations() {
	await i18n.load();
	let missing_translations_set: Set<string> = new Set();
	for (const locale of i18n.locales) {
		try {
			const res = await fetch(
				`${import.meta.env.VITE_MONDEY_API_URL}/static/i18n/${locale}.json`,
				{ cache: "no-cache" },
			);
			let serverData: TranslationSections = {};
			if (!res.ok) {
				console.log(
					`Failed to fetch locale ${locale} with status ${res.status}`,
				);
			} else {
				serverData = await res.json();
			}
			// only keep the sections and keys defined in translationIds,
			// so that keys removed from the code are dropped from the json on save
			const data: TranslationSections = {};
			for (const [section_key, section] of Object.entries(translationIds)) {
				data[section_key] = {};
				for (const [item_key, item] of Object.entries(section)) {
					const value = serverData[section_key]?.[item_key];
					if (typeof value === "string" && value !== "") {
						data[section_key][item_key] = value;
					} else if (locale === "de") {
						// use built-in frontend text for any missing / empty entries in de locale json from server
						data[section_key][item_key] = item;
					} else {
						// otherwise add to list of missing translations
						data[section_key][item_key] = "";
						missing_translations_set.add(`${section_key}.${item_key}`);
					}
				}
			}
			translations[locale] = data;
		} catch {
			console.log(`Failed to fetch locale ${locale}`);
			translations[locale] = translationIds;
		}
	}
	missing_translations = Array.from(missing_translations_set);
	open_edit_translation_modal = missing_translations.length > 0;
	searchTranslations(search);
	loaded = true;
}

async function saveChanges() {
	saveFailed = false;
	for (const lang_id of Object.keys(translations)) {
		const { error } = await updateI18N({
			body: translations[lang_id],
			path: {
				language_id: lang_id,
			},
		});
		if (error) {
			throw error;
		}
	}
	await getTranslations();
}

onMount(() => getTranslations());
</script>

{#snippet translation(section: string, key: string, label: string)}
	<fieldset class="mb-4 min-w-0 rounded-md border border-gray-300 p-3 dark:border-gray-600">
		<legend class="px-1 text-sm font-medium wrap-anywhere text-gray-900 dark:text-white">{label}</legend>
		{#each i18n.locales as lang}
			<div class="mb-1 last:mb-0">
				<InputAutoTranslate
					bind:value={translations[lang][section][key]}
					multiline={section === "frontpageAccordion" && ["summary1", "summary2"].includes(key)}
					locale={lang} de_text={translations.de[section][key]} />
			</div>
		{/each}
	</fieldset>
{/snippet}

<h3 class="mb-3 text-xl font-medium text-gray-900 dark:text-white">{i18n.tr.admin.translations}</h3>
{#if loaded}
	<div class="mb-4 flex items-center gap-4">
		<Search class="w-full max-w-xl" required={false}
			aria-label={i18n.tr.admin.translationSearch}
			placeholder={i18n.tr.admin.translationSearch}
			bind:value={() => search, searchTranslations} />
		<span role="status" class="text-sm text-gray-700 dark:text-gray-300">
			{#if search.trim()}
				{matches.length ? `${matches.length} ${i18n.tr.admin.translationMatches}` : i18n.tr.admin.translationNoMatches}
			{/if}
		</span>
	</div>
	{#if search.trim()}
		{#each matches.slice(0, resultLimit) as {section, key, path} (path)}
			{@render translation(section, key, path)}
		{/each}
		{#if matches.length > resultLimit}
			<Button color="alternative" class="mb-4" onclick={() => resultLimit += batchSize}>
				{i18n.tr.admin.translationMore}
			</Button>
		{/if}
	{:else}
		<Accordion flush>
			{#each Object.entries(translationIds) as [section, items]}
				<AccordionItem>
					{#snippet header()}
						<span class="text-base">{section}</span>
					{/snippet}
					{#each Object.keys(items) as key}
						{@render translation(section, key, key)}
					{/each}
				</AccordionItem>
			{/each}
		</Accordion>
	{/if}
	<div class="translation-save sticky bottom-0 z-10 flex flex-wrap items-center justify-end gap-2 border-t border-gray-200 bg-white py-2 dark:border-gray-700 dark:bg-gray-800">
		{#if saveFailed}<span role="alert" class="text-red-800 dark:text-red-300">{i18n.tr.admin.unableToSave}</span>{/if}
		<SaveButton onclick={() => saveChanges().catch(() => {saveFailed = true;})} />
	</div>
{/if}

<EditTranslationModal bind:open={open_edit_translation_modal} bind:translations={translations} missing_translations={missing_translations} onsave={saveChanges}/>

<style>
	/* Let the save bar follow the viewport when the document scrolls. */
	:global(.main-content):has(.translation-save) {
		overflow: visible;
	}
</style>
