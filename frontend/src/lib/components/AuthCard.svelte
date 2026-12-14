<script lang="ts">
import { Card } from "flowbite-svelte";
import type { Snippet } from "svelte";

let {
	title,
	children,
	footer,
}: {
	title: string;
	children: Snippet;
	footer?: Snippet;
} = $props();
</script>

<div class="mx-auto w-full max-w-[468px] px-4 py-6 sm:px-6">
	<Card class="w-full max-w-none">
		<h1 class="page-heading mb-6 text-center">
			{title}
		</h1>
		{@render children()}
	</Card>
	{#if footer}
		<div class="mt-5 text-gray-700 dark:text-gray-300">
			{@render footer()}
		</div>
	{/if}
</div>
