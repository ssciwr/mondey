<svelte:options runes={true} />

<script lang="ts">
import { goto } from "$app/navigation";
import { Button, Heading, Helper, Input, Label, Modal } from "flowbite-svelte";
import {
	authCookieLogin,
	deleteCurrentUserAccount,
	usersCurrentUser,
	usersPatchCurrentUser,
} from "#lib/client/sdk.gen.ts";
import DeleteAccountModal from "#lib/components/DeleteAccountModal.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { user } from "#lib/stores/userStore.svelte.ts";
import {
	isValidPassword,
	minPasswordLength,
	preventDefault,
} from "#lib/util.ts";

let newPassword = $state(undefined) as string | undefined;
let newPasswordRepeat = $state(undefined) as string | undefined;
let currentPassword = $state(undefined) as string | undefined;
let currentPasswordValid = $state(false);
let passwordChangeSuccess = $state(false);
let showDeleteAccountModal = $state(false);

async function deleteAccount(
	dryRun: boolean,
	password: string,
	inheritors: Record<string, number>,
) {
	return await deleteCurrentUserAccount({
		body: { password, inheritors },
		query: { dry_run: dryRun },
	});
}

async function afterAccountDeleted() {
	user.data = null;
	await goto("/");
}

async function submitNewPassword() {
	currentPasswordValid = false;
	passwordChangeSuccess = false;

	if (currentPassword === undefined || currentPassword === "") {
		alertStore.showAlert(
			i18n.tr.settings.alertTitle,
			i18n.tr.settings.emptyPasswordError,
			true,
			false,
		);
		return;
	}

	if (newPassword === undefined || newPassword === "") {
		alertStore.showAlert(
			i18n.tr.settings.alertTitle,
			i18n.tr.settings.emptyPasswordError,
			true,
			false,
		);
		return;
	}

	if (!isValidPassword(newPassword)) {
		alertStore.showAlert(
			i18n.tr.settings.alertTitle,
			i18n.tr.settings.passwordTooShortError.replace(
				"{minLength}",
				String(minPasswordLength),
			),
			true,
			false,
		);
		return;
	}

	if (newPassword !== newPasswordRepeat) {
		alertStore.showAlert(
			i18n.tr.settings.alertTitle,
			i18n.tr.settings.nonMatchingPasswordsError,
			true,
			false,
		);
		return;
	}

	if (newPassword === currentPassword) {
		alertStore.showAlert(
			i18n.tr.settings.alertTitle,
			i18n.tr.settings.samePasswordsError,
			true,
			false,
		);
		return;
	}

	const currentUser = await usersCurrentUser();

	if (currentUser.error || !currentUser.data) {
		alertStore.showAlert(
			i18n.tr.settings.alertTitle,
			i18n.tr.settings.getUserError,
			true,
			false,
		);
		return;
	}

	const verifyResponse = await authCookieLogin({
		body: {
			username: currentUser.data.email,
			password: currentPassword,
		},
	});

	if (verifyResponse.error) {
		alertStore.showAlert(
			i18n.tr.settings.alertTitle,
			i18n.tr.settings.oldPasswordWrong,
			true,
			false,
		);
		return;
	}

	currentPasswordValid = true;

	const patchResponse = await usersPatchCurrentUser({
		body: {
			password: newPassword,
		},
	});

	if (patchResponse.error) {
		alertStore.showAlert(
			i18n.tr.settings.alertTitle,
			i18n.tr.settings.sendError,
			true,
			false,
		);
		passwordChangeSuccess = false;
	} else {
		passwordChangeSuccess = true;
	}
}
</script>


<div class="m-2 p-2 flex flex-col gap-2 text-gray-700 dark:text-gray-400">
    <Heading
            tag="h4"
            class="m-1 mb-3 p-1 text-center font-bold tracking-tight text-gray-700 dark:text-gray-400"
            id="changePasswordHeading">{i18n.tr.settings.changePassword}</Heading
    >
    <form
            class="mx-auto w-full flex-col space-y-6"
            onsubmit={preventDefault(submitNewPassword)}
    >
        <Label
                class="font-semibold text-gray-700 dark:text-gray-400"
                id="oldPasswordLabel"
                for="oldPassword">{i18n.tr.settings.enterPassword}</Label
        >
        <Input
                bind:value={currentPassword}
                type="password"
                id="oldPassword"
                required
                placeholder={i18n.tr.settings.placeholder}
                autocomplete="current-password"
        />

        <Label
                class="font-semibold text-gray-700 dark:text-gray-400"
                id="newPasswordLabel"
                for="newPassword">{i18n.tr.settings.newPassword}</Label
        >
        <Input
                bind:value={newPassword}
                type="password"
                id="newPassword"
                autocomplete="new-password"
                required
                minlength={minPasswordLength}
                placeholder={i18n.tr.settings.placeholder}
        />
        <Helper id="newPasswordRequirement" class="text-sm">
            {i18n.tr.settings.passwordRequirement.replace("{minLength}", String(minPasswordLength))}
        </Helper>

        <Label
                class="font-semibold text-gray-700 dark:text-gray-400"
                id="newPasswordConfirmLabel"
                for="newPasswordConfirm"
        >{i18n.tr.settings.newPasswordConfirm}</Label
        >
        <Input
                bind:value={newPasswordRepeat}
                type="password"
                id="newPasswordConfirm"
                autocomplete="new-password"
                required
                placeholder={i18n.tr.settings.placeholder}
        />

        <Button id="changePasswordSubmitButton" size="lg" type="submit"
        >{i18n.tr.settings.confirmChange}</Button
        >
    </form>

    <Modal
            id="passwordChangeSuccessModal"
            classes={{ body: "flex flex-col pb-2 mb-2 items-center" }}
            bind:open={passwordChangeSuccess}
            permanent>
		<span class="mb-2 pb-2"
        >{i18n.tr.settings.confirmPasswordChangeSuccess}</span
        >
        <Button
                id="ModalCloseButton"
                type="button"
                onclick={() => {
				newPassword = undefined;
				newPasswordRepeat = undefined;
				currentPassword = "";
				currentPasswordValid = false;
				passwordChangeSuccess = false;
			}}>{i18n.tr.settings.closeWindow}</Button
        >
    </Modal>

    <hr class="border-gray-200 dark:border-gray-700"/>

    <Heading
            tag="h4"
            class="mx-1 p-1 text-center font-bold tracking-tight text-gray-700 dark:text-gray-400"
            id="deleteAccountHeading">{i18n.tr.settings.deleteAccount}</Heading
    >
    <p class="mx-2 text-center">{i18n.tr.settings.deleteAccountDescription}</p>
    <div class="mx-2 flex justify-center">
        <Button
                id="deleteAccountButton"
                color="red"
                size="lg"
                onclick={() => {showDeleteAccountModal = true;}}
        >{i18n.tr.settings.deleteAccount}</Button
        >
    </div>
</div>

<DeleteAccountModal
        bind:open={showDeleteAccountModal}
        deleteRequest={deleteAccount}
        afterDelete={afterAccountDeleted}
/>
