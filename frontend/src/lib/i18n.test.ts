import { describe, expect, it } from "vitest";
import { withDefaults } from "#lib/i18n.svelte.ts";
import { translationIds } from "#lib/translations.ts";

describe("withDefaults", () => {
	it("keeps saved text and fills missing sections, keys and empty values with the defaults", () => {
		const result = withDefaults({
			contact: { pageTitle: "Contact us!", intro: "" },
			removedSection: { old: "dropped" },
		});
		expect(result.contact.pageTitle).toBe("Contact us!");
		expect(result.contact.intro).toBe(translationIds.contact.intro);
		expect(result.contact.phone).toBe(translationIds.contact.phone);
		expect(result.footer).toEqual(translationIds.footer);
		expect(result).not.toHaveProperty("removedSection");
	});
});
