<svelte:options runes={true} />
<script lang="ts">
import { Dropdown, DropdownItem } from "flowbite-svelte";
import { ChevronDownOutline, LanguageOutline } from "flowbite-svelte-icons";
import ISO6391 from "iso-639-1";
import { onMount } from "svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { preventDefault } from "#lib/util.ts";

let { withIcon = false }: { withIcon?: boolean } = $props();

let buttonId = $state("");
onMount(() => {
	buttonId = `locale-${Math.random().toString(20)}`;
});

let dropdownOpen = $state(false);
</script>

<div class="flex my-1 p-1">

	<button
		id={buttonId}
		class="z-10 inline-flex shrink-0 items-center rounded-lg gap-1 bg-gray-100 px-2 py-2.5 text-center text-sm font-medium text-gray-700 hover:bg-gray-200 focus:outline-hidden focus:ring-4 focus:ring-gray-100 dark:border-gray-600 dark:bg-gray-700 dark:text-white dark:hover:bg-gray-600 dark:focus:ring-gray-700"
		type="button"
	>
		{#if withIcon}
			<LanguageOutline size="lg" />
		{/if}
		<span class="max-w-24 truncate">{ISO6391.getNativeName(i18n.selectedLocale) || i18n.selectedLocale}</span>
		<ChevronDownOutline class="size-4" />
	</button>
	<Dropdown simple bind:isOpen={dropdownOpen} class="shadow-md">
		{#each i18n.selectableLocales as locale}
			<DropdownItem
				class="flex items-center font-medium text-sm"
				onclick={preventDefault(() => {
					i18n.locale = locale;
					dropdownOpen = false;
				})}
			>
				{ISO6391.getNativeName(locale) || locale}
			</DropdownItem>
		{/each}
	</Dropdown>
</div>
