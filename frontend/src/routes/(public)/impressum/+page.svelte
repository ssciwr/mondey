<svelte:options runes={true} />

<script lang="ts">
import { P } from "flowbite-svelte";
import { i18n } from "#lib/i18n.svelte.ts";
</script>

<svelte:head>
    <title>{i18n.tr.imprint.pageTitle} - MONDEY</title>
</svelte:head>

<div class="mx-auto max-w-4xl px-4 py-8 md:px-6">
    <h1 class="page-heading mb-2">{i18n.tr.imprint.pageTitle}</h1>
    <P class="whitespace-pre-line text-gray-700 dark:text-gray-300">{i18n.tr.imprint.text}</P>
</div>
