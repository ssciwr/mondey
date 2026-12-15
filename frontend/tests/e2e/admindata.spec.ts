import { expect, test } from "@playwright/test";
import { translationIds as tr } from "#lib/translations.ts";
import { login } from "./utils";

test("admin Data tab", async ({ page }) => {
	await login(page, "admin@mondey.de", "admin");

	// go to admin page
	await expect(
		page.getByRole("link", { name: "Kind hinzufügen" }),
	).toBeVisible();
	await page.getByText("Administration").click();
	await expect(page.getByText("Voraussichtliches Alter")).toBeVisible();

	// go to Daten tab
	await page.getByRole("tab", { name: "Daten" }).click();
	const csv = page.locator("summary").filter({ hasText: tr.admin.importData });
	const chooseData = page.getByRole("button", {
		name: tr.admin.chooseDataFile,
	});
	await expect(page.getByTestId("analyze-1004")).toBeVisible();
	await expect(csv).toBeVisible();
	await expect(chooseData).toBeHidden();
	await csv.click();
	for (const name of [tr.admin.chooseDataFile, tr.admin.chooseLabelsFile]) {
		await expect(page.getByRole("button", { name })).toBeVisible();
	}
	await page.getByTestId("data-csv-file-input").setInputFiles({
		name: "example.csv",
		mimeType: "text/csv",
		buffer: Buffer.from("id"),
	});
	await csv.click();
	const file = page.getByRole("button", { name: "example.csv" });
	await expect(file).toBeHidden();
	await csv.click();
	await expect(file).toBeVisible();
	await csv.click();
	const onlySuspiciousCheckbox = page.getByText("nur verdächtige anzeigen");
	await expect(onlySuspiciousCheckbox).toBeVisible();
	// initially only 1004 is visible as it is the only one marked as suspicious
	await expect(page.getByText("1003")).not.toBeVisible();
	await expect(page.getByText("1004")).toBeVisible();
	await expect(page.getByText("1005")).not.toBeVisible();
	// show all answer sessions
	await onlySuspiciousCheckbox.click();
	await expect(page.getByText("1003")).toBeVisible();
	await expect(page.getByText("1004")).toBeVisible();
	await expect(page.getByText("1005")).toBeVisible();

	// open & close analysis modal
	await page.getByTestId("analyze-1011").click();
	await expect(
		page.getByText(tr.admin.rmsDifferenceFromAverageScore),
	).toBeVisible();
	await page.getByTestId("cancelButton").click();
	await expect(page.getByTestId("cancelButton")).toBeHidden();

	// do a full statistics update
	await page.getByTestId("fullStatsUpdate").click();
	await expect(page.getByText("nur verdächtige anzeigen")).toBeVisible();
	await page.getByTestId("closeUpdateStatsModal").isEnabled();
	await page.getByTestId("closeUpdateStatsModal").click();
	await expect(page.getByTestId("closeUpdateStatsModal")).toBeHidden();
});
