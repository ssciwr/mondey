/*
  Classes for the app's button styles, to be used as the class of a flowbite-svelte Button
  (the Button merges them with its own default classes, so they only need to set what differs from those)
*/
const base =
	"m-1 min-w-48 gap-2 border-2 border-primary-700 rounded-lg shadow-none";
const surface = "bg-primary-50 dark:bg-gray-800 dark:border-primary-500";

export const buttonClasses = {
	primary: `${base} hover:border-primary-800`,
	secondary: `${base} ${surface} text-primary-900 dark:text-primary-200 hover:bg-primary-200 dark:hover:bg-gray-700`,
	danger: `${base} ${surface} text-red-800 dark:text-red-300 hover:bg-red-100 dark:hover:bg-red-950`,
	// larger text, for the more prominent buttons
	large: "py-2 text-base font-semibold",
	// small square buttons with an icon, adjacent icon buttons form a button group (see app.css)
	icon: "btn-icon relative min-w-11 min-h-11 px-2.5 hover:z-1",
	// tooltips of the icon buttons
	tooltip: `${base} ${surface} min-w-auto font-semibold text-primary-900 dark:text-primary-200`,
};
