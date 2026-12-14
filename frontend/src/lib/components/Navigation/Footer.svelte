<svelte:options runes={true} />

<script lang="ts">
import { Footer, FooterLink, FooterLinkGroup } from "flowbite-svelte";
import logo_dark from "#lib/assets/mondey_dark.svg";
import { i18n } from "#lib/i18n.svelte.ts";
//import { FacebookSolid, InstagramSolid } from "flowbite-svelte-icons";
// These can be uncommented to add back in the social media links if later desired (which an email somewhat implied)

/*
// And be placing this below in the HTML.
 <FooterIcon href="/">
          <FacebookSolid class="w-5 h-5 text-white dark:text-zinc-500 hover:text-gray-900 dark:hover:text-white" />
        </FooterIcon>
        <FooterIcon href="/">
          <InstagramSolid class="w-5 h-5 text-white dark:text-zinc-500 hover:text-gray-900 dark:hover:text-white" />
        </FooterIcon>
 */
</script>



  <Footer footerType="socialmedia" class="bg-zinc-700">
    <div class="mx-auto grid max-w-6xl gap-5 sm:grid-cols-2 lg:grid-cols-3 lg:items-start">
      <a href="/" class="sm:col-span-2 lg:col-span-1">
        <img class="h-14 max-w-full lg:h-16" src={logo_dark} alt="MONDEY logo"/>
      </a>
      <div>
        <h2 class="mb-3 text-sm font-semibold text-white uppercase">{i18n.tr.footer.information}</h2>
        <FooterLinkGroup>
          <FooterLink class="mb-2 text-sm text-zinc-300" href="/">{i18n.tr.footer.research}</FooterLink>
          <FooterLink class="mb-2 text-sm text-zinc-300" href="/">{i18n.tr.footer.imprint}</FooterLink>
          <FooterLink class="mb-2 text-sm text-zinc-300" href="/datenschutz">{i18n.tr.footer.privacy}</FooterLink>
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
    <div class="sm:flex sm:items-center sm:justify-between">
      <div class="flex flex-col gap-3 sm:flex-row sm:gap-6">
        <span class="block text-xs text-zinc-300 sm:text-center dark:text-gray-400">
          © 2025 <a href="/" class="hover:underline">{i18n.tr.footer.bottom}</a>
        </span>
        <span class="block text-xs text-zinc-300 sm:text-center dark:text-gray-400">
          <a href="https://github.com/ssciwr/mondey" class="hover:underline">{i18n.tr.footer.website}</a> {i18n.tr.footer.developedByThe} <a href="https://ssc.uni-heidelberg.de" class="hover:underline">Scientific Software Center, Heidelberg University</a>
        </span>
      </div>
    </div>
  </Footer>
