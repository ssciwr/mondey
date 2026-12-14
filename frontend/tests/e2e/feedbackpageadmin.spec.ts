/*

This page will use SQL provided stats data and we will check that the data we expect appears from there,
ratehr than use the UI to manually add the data etc.

 */

import { expect, test } from "@playwright/test";
import { DateTime } from "luxon";
import { login } from "./utils";

test("/children - The gallery of children includes feedback with the relevant milestone groups", async ({
	page,
}) => {
	await login(page, "admin@mondey.de", "admin");
	await expect(
		page.getByText("Wählen Sie ein Kind zur Beobachtung aus"),
	).toBeVisible();

	// Emma Johnson was born 3 months ago
	const birthDate = DateTime.now().minus({ months: 3 });
	const birthMonth = birthDate.setLocale("de").toFormat("LLLL yyyy");
	const emma = page.getByRole("heading", { name: "Emma Johnson" });
	await expect(
		page.getByText(birthMonth, { exact: true }).first(),
	).toBeVisible();
	await emma.click();
	await expect(
		page.getByRole("heading", { level: 1, name: "Emma Johnson" }),
	).toBeVisible();
	await expect(page.getByText(birthMonth, { exact: true })).toBeVisible();

	await page.locator('button:has-text("Feedback zur Entwicklung")').click();

	const feedback = page.getByRole("tabpanel");
	await expect(feedback.getByText("Textlesen", { exact: true })).toBeVisible();
	await expect(
		feedback.getByText("Tanzfähigkeiten", { exact: true }),
	).toBeVisible();

	await expect(
		feedback.getByText("Noch nicht genügend Daten für Feedback"),
	).toBeVisible();
});
