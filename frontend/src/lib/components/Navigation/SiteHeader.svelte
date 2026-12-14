<svelte:options runes={true} />
<script lang="ts">
import type { Snippet } from "svelte";
import logo_dark from "#lib/assets/mondey_dark.svg";
import logo_dark_mobile from "#lib/assets/mondey_dark_mobile.svg";
import logo_light from "#lib/assets/mondey_light.svg";
import logo_light_mobile from "#lib/assets/mondey_light_mobile.svg";

let { nav }: { nav?: Snippet } = $props();
</script>

<header class="fixed inset-x-0 top-0 z-1000 flex h-16 items-center justify-between gap-2 border-b border-gray-200 bg-white px-4 md:static md:px-6 dark:border-gray-700 dark:bg-gray-800">
    <a href="/" class="shrink-0">
        <img src={logo_light} class="hidden h-10 sm:block dark:hidden" alt="MONDEY Logo" />
        <img src={logo_dark} class="hidden h-10 sm:dark:block" alt="MONDEY Logo" />
        <img src={logo_light_mobile} class="block h-9 sm:hidden dark:hidden" alt="MONDEY Logo" />
        <img src={logo_dark_mobile} class="hidden h-9 dark:block sm:dark:hidden" alt="MONDEY Logo" />
    </a>
    {@render nav?.()}
</header>
<div class="h-16 md:hidden"></div>
