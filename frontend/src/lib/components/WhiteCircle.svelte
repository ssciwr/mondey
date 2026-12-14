<svelte:options runes={true} />

<script lang="ts">
let { solid = false } = $props();
</script>

<div class="p-1 rounded-full border-10 border-solid border-milestone-800 dark:border-milestone-100">
    <div class={`rounded-full h-12 w-12 ${solid ? "bg-milestone-800 dark:bg-milestone-100" : ""}`}>
    </div>
</div>
