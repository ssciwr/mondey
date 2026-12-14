<svelte:options runes={true}/>
<script lang="ts">
import { SidebarDropdownWrapper, SidebarItem } from "flowbite-svelte";
import { LanguageOutline } from "flowbite-svelte-icons";
import ISO6391 from "iso-639-1";
import { i18n } from "#lib/i18n.svelte.ts";

let isOpen = $state(false);
</script>

<SidebarDropdownWrapper bind:isOpen label={ISO6391.getNativeName(i18n.locale) || i18n.locale}>
    {#snippet icon()}
        <LanguageOutline size="lg"/>
    {/snippet}
    {#each i18n.locales as locale}
        <SidebarItem label={ISO6391.getNativeName(locale) || locale} aClass="cursor-pointer" onclick={() => {isOpen = false; i18n.locale = locale;}}/>
    {/each}
</SidebarDropdownWrapper>
