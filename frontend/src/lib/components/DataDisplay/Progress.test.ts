import { cleanup, render, screen } from "@testing-library/svelte";
import { afterEach, expect, it } from "vitest";
import Progress from "./Progress.svelte";

afterEach(cleanup);

it.each([
	[0, 0],
	[0.4, 40],
	[2 / 3, 67],
	[0.999, 99],
	[1, 100],
])("displays progress %s as %s percent", (progress, expected) => {
	render(Progress, { progress, label: "Textlesen" });
	const bar = screen.getByRole("progressbar", { name: "Textlesen" });
	expect(bar.getAttribute("aria-valuenow")).toBe(String(expected));
	expect(bar.textContent?.trim()).toBe(`${expected}%`);
});
