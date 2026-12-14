<svelte:options runes={true} />
<script lang="ts">
import { page } from "$app/state";
import SiteHeader from "#lib/components/Navigation/SiteHeader.svelte";
</script>

<SiteHeader />
<h1>{page.status}</h1>
<p>{page.error?.message}</p>
