<script lang='ts'>
import { goto } from "$app/navigation";
import { Button, Card, Tooltip } from "flowbite-svelte";
import { buttonClasses } from "#lib/buttonClasses.ts";
import { i18n } from "#lib/i18n.svelte.ts";
</script>

<Card class="flex justify-center text-center max-w-none bg-additional-color-200 text-gray-900 dark:text-gray-100 min-w-full">
  <h1 class="mb-2 text-balance text-xl font-semibold tracking-tight text-gray-800 md:text-2xl dark:text-white">{i18n.tr.frontpage.heading}</h1>
  <p class="text-gray-700 dark:text-gray-300">{i18n.tr.frontpage.summary}</p>
  <div class="justify-center mb-1 items-center mt-2">
      <Button class={`${buttonClasses.primary} ${buttonClasses.large}`} onclick={() => {
        goto("/signup");
      }}>{i18n.tr.frontpage.buttonLabel}</Button>
      <Tooltip>{i18n.tr.frontpage.toolTip}</Tooltip>
  </div>
</Card>
