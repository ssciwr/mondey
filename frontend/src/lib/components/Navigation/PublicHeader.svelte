<svelte:options runes={true} />
<script lang="ts">
import { afterNavigate } from "$app/navigation";
import { resolve } from "$app/paths";
import {
	Button,
	Drawer,
	Sidebar,
	SidebarGroup,
	SidebarItem,
} from "flowbite-svelte";
import {
	BarsOutline,
	DownloadOutline,
	EnvelopeOutline,
	NewspaperOutline,
	UserOutline,
} from "flowbite-svelte-icons";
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
	{
		icon: NewspaperOutline,
		label: i18n.tr.misc.latest,
		href: resolve("/(public)/aktuelles"),
	},
	{
		icon: DownloadOutline,
		label: i18n.tr.misc.downloads,
		href: resolve("/(public)/downloads"),
	},
	{
		icon: EnvelopeOutline,
		label: i18n.tr.misc.contact,
		href: resolve("/(public)/static/kontakt"),
	},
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

const mobileIconButtonClass =
	"grid size-11 place-items-center rounded-lg text-gray-800 hover:bg-gray-100 dark:text-white dark:hover:bg-gray-700";
</script>

<SiteHeader>
    {#snippet nav()}
        <nav class="hidden items-center gap-2 md:flex md:text-sm lg:gap-6 lg:text-base">
            {#each links as link (link.href)}
                <a class="text-gray-800 hover:underline dark:text-white" href={link.href}>{link.label}</a>
            {/each}
            <DarkModeChooser />
            <Button href={account.href}>{account.label}</Button>
            <LocaleChooser withIcon={true}/>
        </nav>
        <div class="flex items-center gap-1 md:hidden">
            <a class={mobileIconButtonClass} href={account.href} aria-label={account.label}>
                <UserOutline />
            </a>
            <button class={mobileIconButtonClass} onclick={toggleDrawer}
                aria-label={i18n.tr.misc.menu ?? translationIds.misc.menu}
                aria-expanded={drawerOpen} aria-controls="sidebar">
                <BarsOutline />
            </button>
        </div>
    {/snippet}
</SiteHeader>

<div class="md:hidden">
	<!-- Mobile Drawer -->
	<Drawer placement="right" bind:open={drawerOpen} id="sidebar">
		<!-- receives the initial focus, otherwise the first button in the drawer is focused and shows its tooltip -->
		<span data-autofocus tabindex="-1" class="absolute outline-hidden"></span>
		<Sidebar disableBreakpoints position="static" class="rounded-lg" classes={{ div: "rounded-lg", nonactive: "rounded-lg" }}>
				<SidebarGroup class="space-y-2 mt-10">
					{#each links as link (link.href)}
						<SidebarItem label={link.label} href={link.href}>
							{#snippet icon()}
								<link.icon size="lg" />
							{/snippet}
						</SidebarItem>
					{/each}
					<SidebarItem label={account.label} href={account.href}>
						{#snippet icon()}
							<UserOutline size="lg" />
						{/snippet}
					</SidebarItem>
				</SidebarGroup>
				<SidebarGroup border borderClass="space-y-2 pt-4 mt-4 border-t border-gray-200 dark:border-gray-700">
					<!-- Settings -->
					<li><DarkModeChooser labeled /></li>
					<LocaleSidebarDropdown />
				</SidebarGroup>
		</Sidebar>
	</Drawer>
</div>
