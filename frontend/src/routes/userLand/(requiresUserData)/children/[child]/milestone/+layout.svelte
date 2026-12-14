<script lang="ts">
let { children, data } = $props();
</script>

<!-- A new observation mode needs a fresh answer session. -->
{#key data.mode}
    {@render children()}
{/key}
