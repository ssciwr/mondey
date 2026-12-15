import type { ThemeConfig } from "flowbite-svelte";

// Overrides of the flowbite-svelte default component classes
export const flowbiteTheme: ThemeConfig = {
	card: {
		base: "rounded-lg shadow-sm p-4 sm:p-6 text-gray-500 dark:text-gray-400",
	},
	modal: {
		footer:
			"flex-wrap gap-2 space-x-0 max-sm:flex-col max-sm:items-stretch max-sm:[&>button]:m-0 max-sm:[&>button]:min-w-0",
	},
	tabs: { base: "flex-wrap" },
	// full width textareas (the class of an unwrapped textarea can't be set via the theme, so it is set via its parent div)
	textarea: { div: "w-full *:block *:w-full" },
};
