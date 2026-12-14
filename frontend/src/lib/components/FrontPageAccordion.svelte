<svelte:options runes={true} />

<script lang="ts">
import DOMPurify from "dompurify";
import { Accordion, AccordionItem } from "flowbite-svelte";
import { i18n } from "#lib/i18n.svelte.ts";

const sanitizeConfig = {
	ALLOWED_TAGS: ["strong", "p", "i", "ul", "li", "ol"],
	ALLOWED_ATTR: [], // explicitly none
};

function sanitizeHtml(html: string) {
	return DOMPurify.sanitize(html, sanitizeConfig);
}
</script>

<Accordion class="mx-auto max-w-2xl mt-10">
    <AccordionItem>
        {#snippet header()}
        <span>{i18n.tr.frontpageAccordion.heading1}</span>
        {/snippet}
        <div class="mb-4 mt-4 px-4 lg:px-12 text-gray-700 dark:text-gray-400 restore-default-list-elements-behavior">
            {@html sanitizeHtml(i18n.tr.frontpageAccordion.summary1)}
        </div>
    </AccordionItem>

    <!-- Hide FAQ section <AccordionItem>
        {#snippet header()}
        <span>{i18n.tr.frontpageAccordion.heading2}</span>
        {/snippet}
        <div class="mb-4 mt-4 px-4 text-gray-700 dark:text-gray-400 restore-default-list-elements-behavior">
            {@html sanitizeHtml(i18n.tr.frontpageAccordion.summary2)}
        </div>
    </AccordionItem> -->
</Accordion>
