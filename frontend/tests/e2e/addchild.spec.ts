import { expect, test } from "@playwright/test";
import { translationIds } from "../../src/lib/translations";
import { login } from "./utils";

test("/children - Can add Child", async ({ page, isMobile }) => {
	await login(page, "admin@mondey.de", "admin");
	await page.getByRole("link", { name: "Kind hinzufügen" }).click();
	const element_when_adding = page.getByText("Name des Kindes?");
	await expect(element_when_adding).toBeVisible();
	await expect(page.getByTestId("birthMonth")).toBeEnabled();
	await expect(page.getByTestId("birthYear")).toBeEnabled();
});

test("A saved + Neu label uses just the child button's plus icon", async ({
	page,
}) => {
	await page.route("**/static/i18n/de.json", (route) =>
		route.fulfill({
			json: {
				...translationIds,
				childData: { ...translationIds.childData, newChildHeading: "+ Neu" },
			},
		}),
	);
	await login(page, "admin@mondey.de", "admin");
	const link = page.getByRole("link", { name: "Neu", exact: true });
	await expect(link).toHaveText("Neu");
	await expect(link.locator("svg")).toHaveCount(1);
});
