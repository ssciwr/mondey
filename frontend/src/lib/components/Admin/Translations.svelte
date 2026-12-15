<svelte:options runes={true} />

<script lang="ts">
import { Accordion, AccordionItem, Label } from "flowbite-svelte";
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

<h3 class="mb-3 text-xl font-medium text-gray-900 dark:text-white">{i18n.tr.admin.translations}</h3>
{#if loaded}
<Accordion flush>
	{#each Object.entries(translationIds) as [section_key, section]}
		<AccordionItem>
			{#snippet header()}
			<span class="flex gap-2 text-base">
				{section_key}
			</span>
			{/snippet}
			{#each Object.keys(section) as item_key}
				<div class="m-2 mb-4 rounded-md border border-gray-300 p-2 dark:border-gray-600">
					<Label class="mb-2 wrap-anywhere">{item_key}</Label>
					{#each i18n.locales as lang}
						<div class="mb-1">
							<InputAutoTranslate bind:value={translations[lang][section_key][item_key]}
												multiline={section_key === "frontpageAccordion" && ["summary1", "summary2"].indexOf(item_key) !== -1}
												locale={lang} de_text={translations["de"][section_key][item_key]}/>
						</div>
					{/each}
				</div>
			{/each}
		</AccordionItem>
	{/each}
</Accordion>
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
