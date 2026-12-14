<svelte:options runes={true}/>

<script lang="ts">
import { Tooltip } from "flowbite-svelte";
import { isDark } from "#lib/components/DataDisplay/color_utils.ts";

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

let bg_color = `bg-milestone-answer-${index}`;
const text_color =
	index > 2 || index === -1 // Either the last level option ("Zuverlaessig") or Spaeter bewrten(-1)
		? "text-white dark:text-black"
		: "text-gray dark:text-black"; // keep everything always as text-black on dark mode.
</script>

<div class="flex flex-col">
	<button
			type="button"
			onclick={onClick}
			aria-pressed={selected}
			class={`${bg_color} ${text_color} ${selected ? 'opacity-100 outline-hidden ring-4 ring-blue-400' : 'opacity-75 hover:opacity-100'} m-1 rounded-lg border border-gray-200 px-5 py-3 text-center font-medium wrap-anywhere`}
	>
		{#if selected}<span aria-hidden="true">✓ </span>{/if}{@render children?.()}
	</button>

	{#if tooltip}
		<!-- Desktop: Use Tooltip component -->
		<Tooltip class={`${bg_color} ${text_color} dark:${bg_color} hidden lg:block`}>
			{tooltip}
		</Tooltip>
	{/if}
</div>
