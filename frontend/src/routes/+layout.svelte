<svelte:options runes={true} />
<script lang="ts">
import { page } from "$app/state";
import { installSessionExpiryHandler } from "#lib/auth/sessionExpiry.ts";
import { installUserDataIncompleteHandler } from "#lib/auth/userDataIncomplete.ts";
import { buttonClasses } from "#lib/buttonClasses.ts";
import Footer from "#lib/components/Navigation/Footer.svelte";
import SessionReauthenticationModal from "#lib/components/SessionReauthenticationModal.svelte";
import { flowbiteTheme } from "#lib/flowbiteTheme.ts";
import { i18n } from "#lib/i18n.svelte.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { user } from "#lib/stores/userStore.svelte.ts";

import { Button, Modal, ThemeProvider } from "flowbite-svelte";
import { onMount } from "svelte";

import "../app.css";

let { children } = $props();

onMount(() => {
	const uninstallSessionExpiryHandler = installSessionExpiryHandler();
	const uninstallUserDataIncompleteHandler = installUserDataIncompleteHandler();
	void (async () => {
		await user.load();
		await i18n.load();
	})();
	return () => {
		uninstallSessionExpiryHandler();
		uninstallUserDataIncompleteHandler();
	};
});

const alertModalColorClasses: Record<"red" | "yellow", string> = {
	red: "bg-red-50 text-red-800 border-red-300 divide-red-300 dark:bg-red-950 dark:text-red-200 dark:border-red-800 dark:divide-red-800",
	yellow:
		"bg-yellow-50 text-yellow-800 border-yellow-300 divide-yellow-300 dark:bg-yellow-950 dark:text-yellow-200 dark:border-yellow-800 dark:divide-yellow-800",
};

let alertModalColor: "red" | "yellow" | undefined = $derived(
	alertStore.isError ? "red" : alertStore.isAwaitError ? "yellow" : undefined,
);
</script>

<svelte:head>
	<title>MONDEY :: Milestones of Normal Development in Early Years</title>
	<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
	<!-- For iPhone 12 Chrome view width issues -->
</svelte:head>

<ThemeProvider theme={flowbiteTheme}>

	<div
			class="flex-auto items-center justify-center overflow-y-auto pb-2 mb-2 main-content"
	>
		{@render children?.()}
	</div>

	<Modal
		data-testid="alert-modal"
		bind:open={alertStore.isAlertShown}
		class={`w-[calc(100%-2rem)] ${alertModalColor ? alertModalColorClasses[alertModalColor] : ""}`}
		classes={alertModalColor ? { header: `text-gray-900 dark:text-white ${alertModalColorClasses[alertModalColor]}` } : undefined}
		title={alertStore.title}
		autoclose>
		<p class="text-base">{alertStore.message}</p>
		{#snippet footer()}
			<Button class={`${buttonClasses.primary} ${buttonClasses.large}`} onclick={() => {
				if (alertStore.callback) {
					alertStore.callback();
				}
				alertStore.hideAlert();
			}}>{alertStore.buttonText ?? i18n.tr.misc.understood}</Button>
		{/snippet}
	</Modal>

	<SessionReauthenticationModal />


	<Footer compact={page.route.id?.startsWith("/(app)/")} />
</ThemeProvider>
