<svelte:options runes={true} />
<script lang="ts">
import { page } from "$app/state";
import { Button, Input, Label } from "flowbite-svelte";
import { CheckCircleOutline } from "flowbite-svelte-icons";
import { onMount } from "svelte";
import { resetResetPassword } from "#lib/client/sdk.gen.ts";
import AuthCard from "#lib/components/AuthCard.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { preventDefault } from "#lib/util.ts";

let pw = $state("");
let confirmPw = $state("");
let success: boolean = $state(false);

onMount(() => {
	if (
		page.params.code === undefined ||
		page.params.code === null ||
		page.params.code === ""
	) {
		alertStore.showAlert(
			i18n.tr.forgotPw.error,
			i18n.tr.forgotPw.codeError,
			true,
		);
	}
});

async function submitData(): Promise<void> {
	if (pw !== confirmPw) {
		alertStore.showAlert(
			i18n.tr.forgotPw.error,
			i18n.tr.forgotPw.confirmError,
			true,
		);
		return;
	}

	try {
		const { data, error } = await resetResetPassword({
			body: { token: page.params.code ?? "", password: pw },
		});

		if ((!error && data) || error?.detail === "VERIFY_USER_ALREADY_VERIFIED") {
			success = true;
			return;
		}

		console.log(error);
		alertStore.showAlert(
			i18n.tr.forgotPw.error,
			i18n.tr.forgotPw.sendError,
			true,
		);
		success = false;
	} catch (error) {
		alertStore.showAlert(
			i18n.tr.forgotPw.error,
			i18n.tr.forgotPw.sendError,
			true,
			true,
		);
		success = false;
	}
}
</script>

<AuthCard title={i18n.tr.forgotPw.resetHeading}>
	{#if success}
		<p class="mb-4 flex items-center gap-2">
			<CheckCircleOutline size="xl" color="green"/>
			{i18n.tr.forgotPw.successReset}
		</p>
		<Button class="self-center max-sm:w-full" href="/login">{i18n.tr.forgotPw.goToLogin}</Button>
	{:else}
		<form onsubmit={preventDefault(submitData)} class="space-y-5">
			<div class="space-y-2">
				<Label for="restPw">{i18n.tr.forgotPw.inputlabelPw}</Label>
				<Input type="password" bind:value={pw} required id="restPw" autocomplete="new-password"/>
			</div>
			<div class="space-y-2">
				<Label for="restConfirmPw">{i18n.tr.forgotPw.inputlabelPwConfirm}</Label>
				<Input type="password" bind:value={confirmPw} required id="restConfirmPw" autocomplete="new-password"/>
			</div>
			<Button class="w-full" type="submit">{i18n.tr.forgotPw.pending}</Button>
		</form>
	{/if}
</AuthCard>
