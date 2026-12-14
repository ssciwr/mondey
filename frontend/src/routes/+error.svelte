<svelte:options runes={true} />
<script lang="ts">
import { page } from "$app/state";
import AuthCard from "#lib/components/AuthCard.svelte";
import SiteHeader from "#lib/components/Navigation/SiteHeader.svelte";
</script>

<SiteHeader />
<AuthCard title={String(page.status)}>
    <p class="text-center wrap-anywhere text-gray-700 dark:text-gray-200">{page.error?.message}</p>
</AuthCard>
