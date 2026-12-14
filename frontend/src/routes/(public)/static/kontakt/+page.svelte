<script>
import { DescriptionList, Heading, List, P } from "flowbite-svelte";
</script>

<div class="mx-auto max-w-4xl px-4 py-8 sm:px-6">
<Heading tag="h3" class="pb-2 text-center text-gray-900 dark:text-white">Kontaktieren Sie uns!</Heading>
<P class="pb-6 text-center text-gray-700 dark:text-gray-300">Wir freuen uns über Ihre Rückmeldungen und sind dankbar für Anregungen zur Verbesserung unserer Webseite.</P>

<List tag="dl" class="divide-y divide-gray-200 text-gray-900 dark:divide-gray-700 dark:text-white wrap-anywhere">
     <div class="flex flex-col py-4">
       <DescriptionList tag="dt" class="mb-1">Projektleiterin</DescriptionList>
       <DescriptionList tag="dd" class="text-md">Prof. Dr. Sabina Pauen</DescriptionList>
   </div>
   <div class="flex flex-col py-4">
       <DescriptionList tag="dt" class="mb-1">Anschrift</DescriptionList>
       <DescriptionList tag="dd" class="text-md">Psychologisches Institut Universität Heidelberg</DescriptionList>
       <DescriptionList tag="dd" class="text-md">Hauptstraße 47-51 69117 Heidelberg</DescriptionList>
   </div>
       <div class="flex flex-col py-4">
       <DescriptionList tag="dt" class="mb-1">Unsere E-Mail</DescriptionList>
       <DescriptionList tag="dd" class="text-md">mondey@psychologie.uni-heidelberg.de</DescriptionList>
   </div>
   <div class="flex flex-col py-4">
       <DescriptionList tag="dt" class="mb-1">Unsere Telefonnummer</DescriptionList>
       <DescriptionList tag="dd" class="text-md">+49 6221 547369</DescriptionList>
   </div>
</List>
</div>
