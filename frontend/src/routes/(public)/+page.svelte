<svelte:options runes={true} />

<script lang="ts">
import { Banner } from "flowbite-svelte";
import { ExclamationCircleOutline } from "flowbite-svelte-icons";
import FrontPageAbout from "#lib/components/FrontPageAbout.svelte";
import FrontPageAccordion from "#lib/components/FrontPageAccordion.svelte";
import FrontPageBookmarks from "#lib/components/FrontPageBookmarks.svelte";
import FrontPageCard from "#lib/components/FrontPageCard.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
</script>

<Banner
    id="default-banner"
    class="static bottom-0 left-0 z-50 flex justify-between w-full p-4 border-b-0 border-t border-gray-200 bg-gray-100 dark:bg-gray-700 dark:border-gray-600 text-gray-700 dark:text-gray-200"
    classes={{ insideDiv: "flex-row items-center gap-0 md:items-center", dismissable: "static -mx-1.5 -my-1.5 text-inherit" }}>
    <div class="flex items-center mx-auto">
        <p class="flex items-center text-xl font-bold text-gray-700 dark:text-gray-200">
            <ExclamationCircleOutline class="me-3 w-4 h-4 text-gray-700 dark:text-gray-200" />
            <span>{i18n.tr.frontpage.disclaimerPopup}</span>
        </p>
    </div>
</Banner>

<FrontPageCard/>

<FrontPageAbout/>

<div class="flex mt-7 flex-col text-center justify-center items-center space-y-6">
    <h1 class="text-2xl dark:text-white justify-center text-center px-4 text-balance max-w-prose font-bold text-gray-700">{i18n.tr.frontpageBookmarks.title}</h1>
    <FrontPageBookmarks />
</div>

<div class="px-4 mb-6">
    <FrontPageAccordion/>
</div>
