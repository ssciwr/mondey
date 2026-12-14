<script lang="ts">
import { afterNavigate, goto } from "$app/navigation";
import { Button, Drawer, Spinner } from "flowbite-svelte";
import { BarsOutline } from "flowbite-svelte-icons";
import { onMount } from "svelte";
import { currentPath, loginPath } from "#lib/auth/paths.ts";
import AppSidebar from "#lib/components/AppSidebar.svelte";
import SiteHeader from "#lib/components/Navigation/SiteHeader.svelte";
import UserVerify from "#lib/components/UserVerify.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { user } from "#lib/stores/userStore.svelte.ts";

let drawerOpen: boolean = $state(false);

let checkingSession = $state(true);
onMount(async () => {
	await user.load();
	if (!user.data) {
		await goto(loginPath(currentPath()));
	}
	checkingSession = false;
});

afterNavigate(() => {
	drawerOpen = false;
});

let { children } = $props();
</script>

<SiteHeader>
    {#snippet nav()}
        {#if user.data?.is_verified}
            <button id="drawerButton" aria-label={i18n.tr.misc.menu} aria-expanded={drawerOpen}
                    aria-controls="menuDrawer" data-testid="mobile-app-navbar"
                    class="grid size-11 place-items-center rounded-lg text-gray-800 hover:bg-gray-100 md:hidden dark:text-white dark:hover:bg-gray-700"
                    onclick={() => drawerOpen = !drawerOpen}>
                <BarsOutline size="lg" />
            </button>
        {/if}
    {/snippet}
</SiteHeader>


    {#if user.data}
        {#if user.data.is_verified === true}
            <div class = "flex items-start gap-6 p-4 text-sm md:p-6 md:text-base" >

                <!-- desktop version: only sidebar-->
                <div class = "hidden md:block">
                    <AppSidebar />
                </div>

                <!-- mobile version: drawer instead of fixed sidebar-->
                <Drawer placement="right" transitionParams={{duration: 200}} bind:open={drawerOpen} id="menuDrawer">
                    <!-- receives the initial focus, otherwise the first button in the drawer is focused and shows its tooltip -->
                    <span data-autofocus tabindex="-1" class="absolute outline-hidden"></span>
                    <AppSidebar />
                </Drawer>

                <div class = "min-w-0 flex-1">
                    {#if user.isTestAccount}
                        <aside class="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-lg bg-primary-50 p-4 text-primary-900 dark:bg-gray-800 dark:text-primary-200">
                            <strong>{i18n.tr.login.demoAccountNotification}</strong>
                            <Button href="/signup">{i18n.tr.frontpage.buttonLabel}</Button>
                        </aside>
                    {/if}
                    {@render children?.()}
                </div>
            </div>
        {:else}
            <UserVerify />
        {/if}
    {:else if checkingSession}
        <div class="flex justify-center p-8"><Spinner /></div>
    {:else}
        <div
                class="m-2 mx-auto flex w-full items-center justify-center p-2 text-gray-700 dark:text-gray-400"
        >
            <div class="m-2 p-2">
                {i18n.tr.login.notLoggedIn}
            </div>
        </div>
        <Button
                type="button"
                class="dark:bg-primay-700 w-full bg-primary-700 text-center text-sm text-white hover:bg-primary-800 hover:text-white dark:hover:bg-primary-800"
                href="/"
        >
            {i18n.tr.registration.goHome}
        </Button>
    {/if}
