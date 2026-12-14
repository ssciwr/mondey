<script lang="ts">
import { Button, Checkbox, Helper, Input, Label } from "flowbite-svelte";
import { registerRegister } from "#lib/client/sdk.gen.ts";
import { type UserCreate } from "#lib/client/types.gen.ts";
import AuthCard from "#lib/components/AuthCard.svelte";
import ResearchCodeInput from "#lib/components/DataInput/ResearchCodeInput.svelte";
import UserVerify from "#lib/components/UserVerify.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { user } from "#lib/stores/userStore.svelte.ts";
import {
	isValidPassword,
	minPasswordLength,
	preventDefault,
} from "#lib/util.ts";

async function submitData(): Promise<void> {
	if (user.data) {
		// if anonymous test account or otherwise logged in, log them out first.
		await user.logout();
	}

	const userData: UserCreate = {
		email: email,
		password: password,
		is_active: true,
		research_group_id: Number(researchCode),
	};
	const result = await registerRegister({ body: userData });

	if (result.error) {
		console.log("error: ", result.response?.status, result.error.detail);
		let errorMessage = `${i18n.tr.registration.alertMessageError}: ${result.error.detail} ${i18n.tr.registration.infoTitle}`;
		if (result.response?.status === 422) {
			errorMessage = i18n.tr.login.badCredentials;
		}
		alertStore.showAlert(
			i18n.tr.registration.alertMessageTitle,
			errorMessage,
			true,
			false,
		);
	} else {
		console.log("successful transmission: ", result.response?.status);
		success = true;
	}
}

let email = $state("");
let password = $state("");
let passwordConfirm = $state("");
let success = $state(false);
let researchCodeValid = $state(false);
let consentGiven = $state(false);
let passwordLongEnough = $derived(isValidPassword(password));
let passwordValid = $derived(
	passwordLongEnough && password === passwordConfirm,
);

let { researchCode = "" }: { researchCode?: string } = $props();
</script>

<AuthCard title={i18n.tr.registration.heading}>
	{#if success === false}
		<form
			onsubmit={preventDefault(submitData)}
			class="space-y-5"
		>
			<div class="space-y-2">
				<Label for="email">{i18n.tr.registration.emailLabel}</Label>
				<Input
					bind:value={email}
					required
					type="email"
					id="email"
					autocomplete="email"
					placeholder={i18n.tr.registration.emailLabel}
				/>
			</div>

			<div class="space-y-2">
				<Label for="password">{i18n.tr.registration.passwordLabel}</Label>
				<Input
					bind:value={password}
					required
					type="password"
					id="password"
					autocomplete="new-password"
					minlength={minPasswordLength}
					placeholder={i18n.tr.registration.passwordLabel}
					color={password === "" || passwordLongEnough ? 'default' : 'red'}
				/>
				<Helper id="passwordRequirement" class="text-sm">
					{i18n.tr.registration.passwordRequirement.replace(
						"{minLength}",
						String(minPasswordLength),
					)}
				</Helper>
			</div>

			<div class="space-y-2">
				<Label for="passwordConfirm">{i18n.tr.registration.passwordConfirmLabel}</Label>
				<Input
					bind:value={passwordConfirm}
					required
					type="password"
					id="passwordConfirm"
					autocomplete="new-password"
					placeholder={i18n.tr.registration.passwordConfirmLabel}
					color={passwordConfirm === password ? 'default' : 'red'}
				/>
			</div>

			<div class="space-y-2">
				<Label for="researchCode">{i18n.tr.registration.researchCode}</Label>
				<ResearchCodeInput bind:value={researchCode} bind:valid={researchCodeValid} />
			</div>

			<Checkbox bind:checked={consentGiven} id="consent" required>
				<span class="ml-2 dark:text-gray-200">
					{i18n.tr.registration.consentLabel}
					<a
						href="/datenschutz"
						target="_blank"
						rel="noopener noreferrer"
						class="underline hover:text-primary-700"
						>{i18n.tr.registration.consentPrivacyLinkLabel}</a
					>{i18n.tr.registration.consentLabelSuffix}
				</span>
			</Checkbox>

			<Button
				type="submit"
				disabled={!(researchCodeValid && passwordValid && consentGiven)}
				class="w-full"
				>{i18n.tr.registration.submitButtonLabel}</Button
			>
		</form>
	{:else}
		<UserVerify />
	{/if}
</AuthCard>
