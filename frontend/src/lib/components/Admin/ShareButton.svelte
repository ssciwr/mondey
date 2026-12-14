<svelte:options runes={true} />

<script lang="ts">
import { Tooltip } from "flowbite-svelte";
import ShareNodesOutline from "flowbite-svelte-icons/ShareNodesOutline.svelte";
import Button from "flowbite-svelte/Button.svelte";
import { buttonClasses } from "#lib/buttonClasses.ts";
import { i18n } from "#lib/i18n.svelte.ts";
import { translationIds } from "#lib/translations.ts";

let { onclick }: { onclick: (event: Event) => void } = $props();
const label = $derived(
	i18n.tr.childSharing?.share ?? translationIds.childSharing.share,
);
</script>

<Button class={`${buttonClasses.secondary} ${buttonClasses.icon}`} aria-label={label} aria-roledescription={label} {onclick}><ShareNodesOutline class="h-5 w-5" /></Button>
<Tooltip class={buttonClasses.tooltip}>{label}</Tooltip>
