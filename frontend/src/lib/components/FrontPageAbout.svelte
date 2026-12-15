<script lang="ts">
import { goto } from "$app/navigation";
import { Button, Card, Tooltip } from "flowbite-svelte";
import babyFlower from "#lib/assets/babyFlower.jpg";
import { buttonClasses } from "#lib/buttonClasses.ts";
import type { UserCreate } from "#lib/client/index.ts";
import { registerRegister } from "#lib/client/sdk.gen.ts";
import AlertMessage from "#lib/components/AlertMessage.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { user } from "#lib/stores/userStore.svelte.ts";
import { childrenPath } from "#lib/userData.ts";
import { testAccountEmailSuffix } from "#lib/util.ts";

let showAlert = $state(false);
let alertMessage = $state(i18n.tr.registration.alertMessageError);
let registerTestUserButtonDisabled = $state(false);

const registerTestUser = async () => {
	let testAccountData: UserCreate = {
		email: `${((Math.random() + 0.1) * 100000000).toString()}${testAccountEmailSuffix}`,
		password: ((Math.random() + 0.1) * 100000000).toString(), // random 8 digit or more password
		is_active: true,
		research_group_id: 0,
	};
	registerTestUserButtonDisabled = true;
	const result = await registerRegister({ body: testAccountData });

	if (result.error) {
		alertMessage = `${i18n.tr.registration.alertMessageError}: ${result.error.detail}`;
		if (result.response?.status === 422) {
			alertMessage = i18n.tr.login.badCredentials;
		}
		showAlert = true;
	} else {
		const authReturn = await user.login({
			username: testAccountData.email,
			password: testAccountData.password,
		});

		if (authReturn.error) {
			showAlert = true;
			alertMessage = i18n.tr.login.badCredentials;
			console.log("error during login ", authReturn.error.detail);
		} else {
			await user.load();
			if (user.data === null) {
				alertMessage = `${i18n.tr.login.badCredentials}`;
			} else {
				goto(childrenPath);
			}
		}
	}
};
</script>

  <div class="flex mt-6 justify-center min-w-full">
    {#if showAlert}
      <AlertMessage
              title={i18n.tr.registration.alertMessageTitle}
              message={alertMessage}
              onclick={() => {
			showAlert = false;
		}}
      />
    {/if}

    <Card horizontal class="w-full max-w-none p-0 sm:p-0 bg-transparent dark:bg-transparent shadow-none border-none flex items-start md:items-stretch md:gap-6">
      <!-- on md+ the image fills the height of the text and button beside it, cropped to fit -->
      <div class="w-full md:relative md:w-1/3 md:shrink-0">
        <img src={babyFlower} alt="{i18n.tr.frontpageAbout.alt}" class="rounded-lg max-md:w-full max-md:aspect-16/8 max-md:object-cover md:absolute md:inset-0 md:size-full md:object-cover">
      </div>
      <div class="flex items-start flex-col">
      <h1 class="section-heading mb-8 mt-5 md:mt-0">{i18n.tr.frontpageAbout.heading}</h1>
      <p class="mb-3 font-normal max-w-prose text-gray-700 dark:text-gray-400">{i18n.tr.frontpageAbout.summary1}</p>
      <p class="mb-3 font-normal max-w-prose text-gray-700 dark:text-gray-400">{i18n.tr.frontpageAbout.summary2}</p>

        <Button disabled={registerTestUserButtonDisabled} class={`${buttonClasses.primary} ${buttonClasses.large} m-0`} data-testid="anonymousLogin" onclick={registerTestUser}>
          {i18n.tr.frontpageAbout.tryDemo}
        </Button>
        <Tooltip>{i18n.tr.frontpageAbout.tryDemoTooltip}</Tooltip>
      </div>
    </Card>
  </div>
