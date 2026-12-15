<svelte:options runes={true} />

<script lang="ts">
import { DescriptionList, List, P } from "flowbite-svelte";
import { i18n } from "#lib/i18n.svelte.ts";

const contact = $derived(i18n.tr.contact);
</script>

<svelte:head>
    <title>{i18n.tr.footer.contact} - MONDEY</title>
</svelte:head>

<div class="mx-auto max-w-4xl px-4 py-8 sm:px-6">
    <h1 class="page-heading pb-2 text-center">{contact.pageTitle}</h1>
    <P class="pb-6 text-center text-gray-700 dark:text-gray-300">{contact.intro}</P>

    <List tag="dl" class="divide-y divide-gray-200 text-gray-900 dark:divide-gray-700 dark:text-white wrap-anywhere">
        <div class="flex flex-col py-4">
            <DescriptionList tag="dt" class="mb-1">{contact.projectLeadLabel}</DescriptionList>
            <DescriptionList tag="dd" class="text-md">{contact.projectLead}</DescriptionList>
        </div>
        <div class="flex flex-col py-4">
            <DescriptionList tag="dt" class="mb-1">{contact.addressLabel}</DescriptionList>
            <DescriptionList tag="dd" class="text-md">{contact.institute}</DescriptionList>
            <DescriptionList tag="dd" class="text-md">{contact.address}</DescriptionList>
        </div>
        <div class="flex flex-col py-4">
            <DescriptionList tag="dt" class="mb-1">{contact.emailLabel}</DescriptionList>
            <DescriptionList tag="dd" class="text-md">
                <a href="mailto:{contact.email}" class="hover:underline">{contact.email}</a>
            </DescriptionList>
        </div>
        <div class="flex flex-col py-4">
            <DescriptionList tag="dt" class="mb-1">{contact.phoneLabel}</DescriptionList>
            <DescriptionList tag="dd" class="text-md">
                <a href="tel:{contact.phone.replace(/[^+\d]/g, '')}" class="hover:underline">{contact.phone}</a>
            </DescriptionList>
        </div>
    </List>
</div>
