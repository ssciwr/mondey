<svelte:options runes={true}/>

<script lang="ts">
import { Tooltip } from "flowbite-svelte";

let {
	selected = false,
	index = 0,
	tooltip = "",
	onClick = () => {
		console.log("Button clicked");
	},
	children,
}: {
	selected: boolean;
	index: number;
	tooltip: string;
	onClick: () => void;
	children: any;
} = $props();

const bgColor = $derived(`bg-milestone-answer-${index}`);
</script>

<div class="flex flex-col">
	<button
			type="button"
			onclick={onClick}
			aria-pressed={selected}
			class={`${bgColor} text-black hover:brightness-110 ${selected ? 'ring-4 ring-blue-500' : ''} m-1 rounded-lg border border-gray-200 dark:border-gray-700 px-5 py-3 text-center font-medium wrap-anywhere`}
	>
		{#if selected}<span aria-hidden="true">✓ </span>{/if}{@render children?.()}
	</button>

	{#if tooltip}
		<!-- Desktop: Use Tooltip component -->
		<Tooltip class={`${bgColor} text-black dark:${bgColor} hidden lg:block`}>
			{tooltip}
		</Tooltip>
	{/if}
</div>
