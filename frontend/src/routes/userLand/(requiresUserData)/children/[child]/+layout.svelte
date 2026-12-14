<script lang="ts">
let { children, data } = $props();
</script>

<!-- A new child needs a fresh form and answer session. -->
{#key data.child.id}
    {@render children()}
{/key}
