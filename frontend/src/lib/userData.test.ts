import { describe, expect, it } from "vitest";
import { safeIntendedPath } from "#lib/userData.ts";

const currentUrl = new URL("https://example.com/login");

describe("safeIntendedPath", () => {
	it("keeps a same-origin path with its query", () => {
		expect(safeIntendedPath("/milestone?id=3", currentUrl)).toBe(
			"/milestone?id=3",
		);
	});

	it("falls back to the children page for missing or foreign paths", () => {
		expect(safeIntendedPath(null, currentUrl)).toBe("/children");
		expect(safeIntendedPath("https://evil.example/x", currentUrl)).toBe(
			"/children",
		);
	});
});
