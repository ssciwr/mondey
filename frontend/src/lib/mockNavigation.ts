import { SvelteURL } from "svelte/reactivity";
import { vi } from "vitest";

// Let component tests observe URL changes without mounting the SvelteKit router.
export const url = new SvelteURL("http://localhost/");
export const goto = vi.fn((destination: string | URL) => {
	url.href = new URL(destination, url.href).href;
});

vi.mock("$app/state", () => ({ page: { url }, navigating: { to: null } }));
vi.mock("$app/navigation", () => ({ goto }));

// the route params and the child loaded for them
export const params = { child: "1" };
export const child = {
	id: 1,
	name: "Emma",
	birth_month: 1,
	birth_year: 2025,
	has_image: false,
};
