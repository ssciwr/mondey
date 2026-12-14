<script lang="ts">
import { Button } from "flowbite-svelte";
import { EnvelopeOutline } from "flowbite-svelte-icons";
import AuthCard from "#lib/components/AuthCard.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
</script>

<AuthCard title={i18n.tr.registration.verifyHeading || i18n.tr.login.notVerifiedTitle}>
    <EnvelopeOutline size="xl" class="mx-auto mb-3 text-primary-700 dark:text-primary-300" />
    <p class="mb-5 text-center text-gray-700 dark:text-gray-200">{i18n.tr.registration.successMessage}</p>
    <Button class="self-center max-sm:w-full" href="/login">{i18n.tr.forgotPw.goToLogin}</Button>
</AuthCard>
