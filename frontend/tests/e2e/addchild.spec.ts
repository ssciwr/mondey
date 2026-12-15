import { expect, test } from "@playwright/test";
import { login } from "./utils";

test("/children - Can add Child", async ({ page, isMobile }) => {
	await login(page, "admin@mondey.de", "admin");
	await page.getByRole("link", { name: "Kind hinzufügen" }).click();
	const element_when_adding = page.getByText("Name des Kindes?");
	await expect(element_when_adding).toBeVisible();
	await expect(page.getByTestId("birthMonth")).toBeEnabled();
	await expect(page.getByTestId("birthYear")).toBeEnabled();
});
