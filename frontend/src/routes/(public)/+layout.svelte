<svelte:options runes={true} />
<script lang="ts">
import PublicHeader from "#lib/components/Navigation/PublicHeader.svelte";

let { children } = $props();
</script>

<PublicHeader />
{@render children?.()}
