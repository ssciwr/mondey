<svelte:options runes={true} />
<script lang="ts">
import { resolve } from "$app/paths";
import { Button, Input, Label } from "flowbite-svelte";
import { resetForgotPassword } from "#lib/client/index.ts";
import AuthCard from "#lib/components/AuthCard.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { translationIds } from "#lib/translations.ts";
import { preventDefault } from "#lib/util.ts";

let userEmail = $state("");
let confirmEmail = $state("");

let showSuccess = $state(false);

async function submitData(): Promise<void> {
	if (userEmail !== confirmEmail) {
		alertStore.showAlert(
			i18n.tr.forgotPw.alertTitle,
			i18n.tr.forgotPw.confirmError,
			true,
			false,
		);
		return;
	}

	const response = await resetForgotPassword({
		body: {
			email: userEmail,
		},
	});

	if (response.error) {
		console.log("error: ", response.error);
		let errorMessage = i18n.tr.forgotPw.sendError;
		if (response.response?.status === 422) {
			errorMessage = i18n.tr.login.badCredentials;
		}
		alertStore.showAlert(
			i18n.tr.forgotPw.alertTitle,
			errorMessage,
			true,
			false,
		);
	} else {
		console.log("successful transmission of forgot password email");
		console.log("response: ", response);
		showSuccess = true;
	}
}
</script>

<AuthCard title={i18n.tr.forgotPw.heading}>
	{#if !showSuccess}
		<form class="space-y-5" onsubmit={preventDefault(submitData)}>
			<div class="space-y-2">
				<Label for="email">{i18n.tr.forgotPw.email || translationIds.forgotPw.email}</Label>
				<Input id="email" type="email" autocomplete="email" required bind:value={userEmail} />
			</div>
			<div class="space-y-2">
				<Label for="confirmEmail">{i18n.tr.forgotPw.confirmEmail || translationIds.forgotPw.confirmEmail}</Label>
				<Input id="confirmEmail" type="email" autocomplete="off" required bind:value={confirmEmail} />
			</div>
			<Button class="w-full" type="submit">{i18n.tr.forgotPw.pending}</Button>
		</form>
	{:else}
		<p class="mb-5 text-center text-gray-700 dark:text-gray-200">{i18n.tr.forgotPw.success}</p>
		<Button class="self-center max-sm:w-full" href={resolve("/(public)/login")}>{i18n.tr.forgotPw.goToLogin}</Button>
	{/if}
</AuthCard>
