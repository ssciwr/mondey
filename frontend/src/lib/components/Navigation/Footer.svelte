<svelte:options runes={true} />

<script lang="ts">
import { Footer, FooterLink, FooterLinkGroup } from "flowbite-svelte";
import logo_dark from "#lib/assets/mondey_dark.svg";
import { i18n } from "#lib/i18n.svelte.ts";

let { compact = false }: { compact?: boolean } = $props();
const links = $derived([
	{ label: i18n.tr.footer.research, href: "/" },
	{ label: i18n.tr.footer.imprint, href: "/" },
	{ label: i18n.tr.footer.privacy, href: "/datenschutz" },
]);
</script>

<Footer footerType="socialmedia" class={compact ? "bg-zinc-700 px-4 py-4 md:px-6" : "bg-zinc-700"}>
  {#if compact}
    <div class="mb-3 flex flex-wrap gap-x-5 gap-y-2 text-sm text-zinc-100">
      {#each links as link}
        <a href={link.href} class="hover:underline">{link.label}</a>
      {/each}
      <a href="/static/kontakt" class="hover:underline">{i18n.tr.footer.contact}</a>
    </div>
  {:else}
    <div class="mx-auto grid max-w-6xl gap-5 sm:grid-cols-2 lg:grid-cols-3 lg:items-start">
      <a href="/" class="sm:col-span-2 lg:col-span-1">
        <img class="h-14 max-w-full lg:h-16" src={logo_dark} alt="MONDEY logo"/>
      </a>
      <div>
        <h2 class="mb-3 text-sm font-semibold text-white uppercase">{i18n.tr.footer.information}</h2>
        <FooterLinkGroup>
          {#each links as link}
            <FooterLink class="mb-2 text-sm text-zinc-300" href={link.href}>{link.label}</FooterLink>
          {/each}
        </FooterLinkGroup>
      </div>
      <div>
        <h2 class="mb-3 text-sm font-semibold uppercase text-white">{i18n.tr.footer.contact}</h2>
        <ul class="space-y-2 text-sm text-zinc-300">
          <li><a href="tel:+496221547369" class="hover:text-white">+49 6221 547369</a></li>
          <li>
            <a href="https://maps.google.com/?q=PsychologischesInstitutderUniversitaetHeidelberg" class="hover:text-white" target="_blank" rel="noopener noreferrer">
              Hauptstraße 47-51, 69117 Heidelberg
            </a>
          </li>
          <li>
            <a href="mailto:mondey@psychologie.uni-heidelberg.de" class="wrap-anywhere hover:text-white">
              mondey@<wbr />psychologie.uni-heidelberg.de
            </a>
          </li>
        </ul>
      </div>
    </div>
    <hr class="my-5 border-gray-500 sm:mx-auto dark:border-gray-700 lg:my-8" />
  {/if}
      <div class="flex flex-wrap gap-x-6 gap-y-1">
        <span class="block text-xs text-zinc-300 sm:text-center dark:text-gray-400">
          © 2025 <a href="/" class="hover:underline">{i18n.tr.footer.bottom}</a>
        </span>
        <span class="block text-xs text-zinc-300 sm:text-center dark:text-gray-400">
          <a href="https://github.com/ssciwr/mondey" class="hover:underline">{i18n.tr.footer.website}</a> {i18n.tr.footer.developedByThe} <a href="https://ssc.uni-heidelberg.de" class="hover:underline">Scientific Software Center, Heidelberg University</a>
        </span>
      </div>
</Footer>
