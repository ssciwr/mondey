<svelte:options runes={true} />
<script lang="ts">
import { afterNavigate } from "$app/navigation";
import { resolve } from "$app/paths";
import {
	Button,
	Drawer,
	NavHamburger,
	NavLi,
	NavUl,
	Sidebar,
	SidebarGroup,
	SidebarItem,
} from "flowbite-svelte";
import {
	BarsOutline,
	ProfileCardSolid,
	SunOutline,
	UserOutline,
} from "flowbite-svelte-icons";
import { buttonClasses } from "#lib/buttonClasses.ts";
import DarkModeChooser from "#lib/components/DarkModeChooser.svelte";
import LocaleChooser from "#lib/components/LocaleChooser.svelte";
import LocaleSidebarDropdown from "#lib/components/LocaleSidebarDropdown.svelte";
import SiteHeader from "#lib/components/Navigation/SiteHeader.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { user } from "#lib/stores/userStore.svelte.ts";
import { translationIds } from "#lib/translations.ts";

let drawerOpen = $state(false);

afterNavigate(() => {
	drawerOpen = false;
});

function toggleDrawer() {
	drawerOpen = !drawerOpen;
}

const loginHref = resolve("/(public)/login");
const links = $derived([
	{ label: i18n.tr.misc.latest, href: resolve("/(public)/aktuelles") },
	{ label: i18n.tr.misc.downloads, href: resolve("/(public)/downloads") },
	{ label: i18n.tr.misc.contact, href: resolve("/(public)/static/kontakt") },
]);
// signed-out visitors log in, signed-in users go to their children
const account = $derived(
	user.data === null
		? { label: i18n.tr.login.profileButtonLabelDefault, href: loginHref }
		: {
				label: i18n.tr.registration.goHome,
				href: resolve("/(app)/(requiresUserData)/children"),
			},
);

// white icon buttons in the mobile header
const mobileIconButtonClass = `${buttonClasses.primary} ${buttonClasses.icon} rounded-md p-2 bg-white text-primary-700 hover:bg-white dark:bg-primary-700 dark:text-white dark:hover:bg-primary-700`;
</script>

<SiteHeader>
	{#snippet nav()}
		<NavHamburger />
		<NavUl classes={{ ul: "flex flex-col p-0 md:flex-row md:gap-6 md:justify-right md:text-[1rem] md:font-normal items-center" }}>
			{#each links as link (link.href)}
				<NavLi class="hover:cursor-pointer md:p-0" href={link.href}>{link.label}</NavLi>
			{/each}

			<DarkModeChooser />
			<Button type="button" class="my-2 w-full" href={account.href} size="lg">{account.label}</Button>

			<LocaleChooser withIcon={true}/>
		</NavUl>
	{/snippet}
</SiteHeader>

<!-- Mobile Layout -->
<div class="md:hidden">
	<!-- Mobile Log in -->
	<div class="z-1000 fixed top-[0.8rem] left-4">
		<Button class={mobileIconButtonClass} href={loginHref}>
			<UserOutline />
		</Button>
	</div>
	<!-- Mobile Navigation -->
	<div class="z-1000 fixed top-[0.8rem] right-4">
		<Button
			class={mobileIconButtonClass}
			onclick={toggleDrawer}
			aria-label={i18n.tr.misc.menu ?? translationIds.misc.menu}
			aria-expanded={drawerOpen}
			aria-controls="sidebar"
		>
			<BarsOutline />
		</Button>
	</div>

	<!-- Mobile Drawer -->
	<Drawer placement="right" bind:open={drawerOpen} id="sidebar">
		<!-- receives the initial focus, otherwise the first button in the drawer is focused and shows its tooltip -->
		<span data-autofocus tabindex="-1" class="absolute outline-hidden"></span>
		<Sidebar disableBreakpoints position="static">
				<SidebarGroup class="space-y-2 mt-10">
					{#each links as link (link.href)}
						<SidebarItem label={link.label} href={link.href}>
							{#snippet icon()}
								<BarsOutline size="lg" />
							{/snippet}
						</SidebarItem>
					{/each}
					<SidebarItem label={account.label} href={account.href}>
						{#snippet icon()}
							<ProfileCardSolid size="lg" />
						{/snippet}
					</SidebarItem>
				</SidebarGroup>
				<SidebarGroup border borderClass="space-y-2 pt-4 mt-4 border-t border-gray-200 dark:border-gray-700">
					<!-- Settings -->
					<SidebarItem>
						{#snippet icon()}
							<SunOutline />
						{/snippet}
						{#snippet subtext()}
							<DarkModeChooser />
						{/snippet}
					</SidebarItem>
					<LocaleSidebarDropdown />
				</SidebarGroup>
		</Sidebar>
	</Drawer>
</div>
