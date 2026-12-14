<script lang="ts">
import { DarkMode } from "flowbite-svelte";
import { MoonSolid, SunSolid } from "flowbite-svelte-icons";
import { i18n } from "#lib/i18n.svelte.ts";

let { labeled = false }: { labeled?: boolean } = $props();
</script>

<DarkMode ariaLabel={i18n.tr.frontpage.toggleDarkmode}
    title={i18n.tr.frontpage.toggleDarkmode}
    class="rounded-lg p-2 text-gray-700 hover:bg-primary-50 dark:text-gray-200 dark:hover:bg-gray-700 {labeled ? 'w-full text-start' : ''}">
    {#snippet darkIcon()}
        <span class="flex items-center gap-3 text-base">
            <MoonSolid />
            {#if labeled}{i18n.tr.frontpage.toggleDarkmode}{/if}
        </span>
    {/snippet}
    {#snippet lightIcon()}
        <span class="flex items-center gap-3 text-base">
            <SunSolid />
            {#if labeled}{i18n.tr.frontpage.toggleDarkmode}{/if}
        </span>
    {/snippet}
</DarkMode>
