<svelte:options runes={true} />
<script lang="ts">
import { resolve } from "$app/paths";

import { alertStore } from "#lib/stores/alertStore.svelte.ts";

import { goto } from "$app/navigation";
import { Alert, Button, Input, Label } from "flowbite-svelte";
import { verifyRequestToken } from "#lib/client/sdk.gen.ts";
import AuthCard from "#lib/components/AuthCard.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { user } from "#lib/stores/userStore.svelte.ts";
import { safeIntendedPath } from "#lib/userData.ts";
import { preventDefault } from "#lib/util.ts";

import { page } from "$app/state";

// functionality
async function submitData(): Promise<void> {
	notVerified = false;
	activationEmailSent = false;
	const authReturn = await user.login({
		username: username,
		password: password,
	});
	if (authReturn.error) {
		// The account exists and the password is correct, but the email address was
		// never activated. Say so, rather than claiming the credentials are wrong.
		if (authReturn.error.detail === "LOGIN_USER_NOT_VERIFIED") {
			notVerified = true;
		} else {
			alertStore.showAlert(
				i18n.tr.login.alertMessageTitle,
				i18n.tr.login.badCredentials,
				true,
				false,
			);
		}
		console.log("error during login ", authReturn.error.detail);
	} else {
		await user.load();
		if (user.data === null) {
			console.log("error retrieving active user");
			alertStore.showAlert(
				i18n.tr.login.alertMessageTitle,
				i18n.tr.login.unauthorized,
				true,
				false,
			);
		} else {
			// The (app) layout sends the user to the data form first if needed.
			goto(
				safeIntendedPath(page.url.searchParams.get("intendedpath"), page.url),
			);
		}
	}
}

async function resendActivationEmail(): Promise<void> {
	sendingActivationEmail = true;
	const { error } = await verifyRequestToken({ body: { email: username } });
	sendingActivationEmail = false;
	if (error) {
		console.log("error requesting activation email ", error);
		alertStore.showAlert(
			i18n.tr.login.alertMessageTitle,
			i18n.tr.login.resendActivationError,
			true,
			false,
		);
		return;
	}
	activationEmailSent = true;
}

// form data and variables

let username = $state("");
let password = $state("");
let notVerified = $state(false);
let sendingActivationEmail = $state(false);
let activationEmailSent = $state(false);
</script>

<AuthCard title={i18n.tr.login.heading}>
	<form
		onsubmit={preventDefault(submitData)}
		class="space-y-5"
	>
		<div class="space-y-2">
			<Label for="username">{i18n.tr.login.usernameLabel}</Label>
			<Input
				type="email"
				bind:value={username}
				autocomplete="username"
				id="username"
				placeholder={i18n.tr.login.usernameLabel}
				required
			/>
		</div>
		<div class="space-y-2">
			<Label for="password">{i18n.tr.login.passwordLabel}</Label>
			<Input
				type="password"
				bind:value={password}
				autocomplete="current-password"
				id="password"
				placeholder={i18n.tr.login.passwordLabel}
				required
			/>
			<a href={resolve("/(public)/forgotPassword")} class="mt-2 inline-block text-primary-700 hover:underline dark:text-primary-300">
				{i18n.tr.login.forgotPassword}</a>
		</div>

		<Button
			class="w-full"
			type="submit">{i18n.tr.login.submitButtonLabel}</Button
		>
	</form>

	{#if notVerified}
		<Alert color="yellow" class="m-2" id="notVerifiedAlert">
			<span class="font-semibold">{i18n.tr.login.notVerifiedTitle}</span>
			<p class="mt-1">{i18n.tr.login.notVerifiedMessage}</p>
			{#if activationEmailSent}
				<p class="mt-3 font-semibold" id="activationEmailSent">
					{i18n.tr.login.resendActivationSent}
				</p>
			{:else}
				<Button
					id="resendActivationButton"
					class="mt-3"
					size="sm"
					disabled={sendingActivationEmail}
					onclick={resendActivationEmail}
					>{i18n.tr.login.resendActivation}</Button
				>
			{/if}
		</Alert>
	{/if}
	{#snippet footer()}
		{i18n.tr.login.notRegistered}
		<a href={resolve("/(public)/signup/[[code]]", {})} class="text-primary-700 hover:underline dark:text-primary-300">
			{i18n.tr.login.registerNew}
		</a>
	{/snippet}
</AuthCard>
