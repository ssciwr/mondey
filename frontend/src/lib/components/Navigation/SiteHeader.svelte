<svelte:options runes={true} />
<script lang="ts">
import { NavBrand, Navbar } from "flowbite-svelte";
import type { Snippet } from "svelte";
import logo_dark from "#lib/assets/mondey_dark.svg";
import logo_dark_mobile from "#lib/assets/mondey_dark_mobile.svg";
import logo_light from "#lib/assets/mondey_light.svg";
import logo_light_mobile from "#lib/assets/mondey_light_mobile.svg";

// nav: extra items for the desktop navigation bar, next to the logo
let { nav }: { nav?: Snippet } = $props();
</script>

<div class="fixed inset-x-0 pt-[1.1rem] pb-4 border-b border-[lightgray] bg-white z-1000 dark:bg-gray-800 md:hidden w-full text-center flex justify-center items-center shadow-lg">
	<a href="/#">
		<!-- Desktop logos -->
		<img src={logo_light} class="hidden sm:block dark:hidden h-10" alt="MONDEY Logo" />
		<img src={logo_dark} class="hidden sm:dark:block h-10" alt="MONDEY Logo" />
		<!-- Mobile logos -->
		<img src={logo_light_mobile} class="block sm:hidden dark:hidden h-10" alt="MONDEY Logo" />
		<img src={logo_dark_mobile} class="hidden dark:block sm:dark:hidden h-10" alt="MONDEY Logo" />
	</a>
</div>
<!-- Desktop Navigation -->
<div class="hidden md:block">
	<Navbar>
		<div>
			<NavBrand href="/#" class="z-1000">
				<img src={logo_light} class="mt-6 block h-12 dark:hidden" alt="MONDEY Logo" />
				<img src={logo_dark} class="mt-6 hidden h-12 dark:block" alt="MONDEY Logo" />
			</NavBrand>
		</div>
		{@render nav?.()}
	</Navbar>
</div>
<!-- Spacer to account for the fixed mobile header -->
<div class="md:hidden min-h-20"></div>
