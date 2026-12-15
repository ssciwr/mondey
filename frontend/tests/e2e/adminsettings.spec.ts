import { expect, test } from "@playwright/test";
import { translationIds as tr } from "#lib/translations.ts";
import { login } from "./utils";

test("admin settings document upload", async ({ page, browserName }) => {
	test.skip(
		browserName !== "chromium",
		"This test only works in chromium in CI for some reason",
	);
	await login(page, "admin@mondey.de", "admin");

	// go to admin page
	await expect(
		page.getByRole("link", { name: "Kind hinzufügen" }),
	).toBeVisible();
	await page.getByText("Administration").click();
	await expect(page.getByText("Voraussichtliches Alter")).toBeVisible();

	// go to AdminDocuments tab
	await page.getByText("Dokumente").click();
	await expect(page.getByText("Mondey-Publikationen")).toBeVisible();

	// Click add button to open upload modal
	await page.getByRole("button", { name: "Hinzufügen" }).click();
	await expect(page.getByText("Dokument hochladen")).toBeVisible();

	// Generate a unique name & description for this document
	const testTitle = `doc-${crypto.randomUUID()}`;
	const testDescription = `desc-${crypto.randomUUID()}`;
	await page.fill("#title", testTitle);
	await page.fill("#description", testDescription);

	// Upload minimal PDF file
	const pdfFileToUpload = {
		name: `${testTitle}.pdf`,
		mimeType: "application/pdf",
		buffer: Buffer.from(
			"%PDF-1.1\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Size 1/Root 1 0 R>>\nstartxref\n15\n%%EOF",
			"binary",
		),
	};
	const fileInput = page.locator('input[type="file"]');
	await fileInput.setInputFiles([pdfFileToUpload]);

	// Submit
	await page.getByRole("button", { name: "Hochladen" }).click();

	// wait for modal to close and verify document appears in table
	await expect(page.getByText("Dokument hochladen")).toBeHidden();
	await expect(page.getByText(testTitle)).toBeVisible();

	// check that the uploaded document appears on the downloads page
	await page.goto("/downloads", { waitUntil: "networkidle" });
	const card = page.getByTestId(testTitle);
	await expect(card).toBeVisible();
	await expect(card.getByText(testTitle)).toBeVisible();

	// check that we can download the document from the downloads page
	const downloadPromise = page.waitForEvent("download");
	await card.getByText("Herunterladen").click();
	const download = await downloadPromise;
	expect(download.suggestedFilename()).toEqual(`${testTitle}.pdf`);
});

test("a failed feedback update restores the switches and can be retried", async ({
	page,
}) => {
	await login(page, "admin@mondey.de", "admin");
	await expect(
		page.getByRole("link", { name: "Kind hinzufügen" }),
	).toBeVisible();
	const settings = {
		hide_all_feedback: false,
		hide_milestone_feedback: false,
		hide_milestone_group_feedback: true,
	};
	let attempts = 0;
	await page.route("**/api/admin/settings/", (route) => {
		if (route.request().method() === "GET")
			return route.fulfill({ json: settings });
		expect(route.request().postDataJSON()).toEqual({ hide_all_feedback: true });
		if (++attempts === 1) return route.fulfill({ status: 500, json: {} });
		return route.fulfill({ json: { ...settings, hide_all_feedback: true } });
	});
	await page.goto("/admin?tab=feedback");
	const master = page.locator("#hide-all-feedback");
	const dependent = page.locator("#hide-milestone-feedback");
	await page.locator('label[for="hide-all-feedback"]').click();
	await expect(page.getByText("Fehler beim Speichern")).toBeVisible();
	await expect(master).not.toBeChecked();
	await expect(dependent).toBeEnabled();
	await expect(page.locator("#hide-milestone-group-feedback")).toBeChecked();
	await page.getByRole("button", { name: "Erneut versuchen" }).click();
	await expect(page.getByText("Gespeichert", { exact: true })).toBeVisible();
	await expect(master).toBeChecked();
	await expect(dependent).toBeDisabled();
});

test("translation search keeps edits across languages and saves unfiltered data", async ({
	page,
}) => {
	await login(page, "admin@mondey.de", "admin");
	await expect(
		page.getByRole("link", { name: "Kind hinzufügen" }),
	).toBeVisible();

	const english = structuredClone(tr);
	english.admin.importData = "Import a spreadsheet";
	english.admin.date = "";
	await page.route("**/static/i18n/de.json", (route) =>
		route.fulfill({ json: tr }),
	);
	await page.route("**/static/i18n/en.json", (route) =>
		route.fulfill({ json: english }),
	);
	const saved: Record<string, typeof tr> = {};
	for (const lang of ["de", "en"]) {
		await page.route(`**/api/admin/i18n/${lang}`, (route) => {
			saved[lang] = route.request().postDataJSON();
			return route.fulfill({ json: {} });
		});
	}

	await page.goto("/admin?tab=translations");
	await expect(page.getByRole("dialog")).toContainText(
		tr.admin.missingTranslations,
	);
	await page.getByTestId("cancelButton").click();

	const search = page.getByRole("searchbox", {
		name: tr.admin.translationSearch,
	});
	await expect(page.getByRole("dialog")).toBeHidden();
	await search.click();
	await search.fill(" SPREADSHEET ");
	const result = page.getByRole("group", {
		name: "admin.importData",
		exact: true,
	});
	await expect(result).toBeVisible();
	await expect(result.getByRole("textbox").first()).toHaveValue(
		tr.admin.importData,
	);
	const field = result.getByRole("textbox").last();
	await field.fill("Import CSV");
	await expect(field).toBeFocused();
	await search.fill("no-such-translation");
	await expect(page.getByText(tr.admin.translationNoMatches)).toBeVisible();
	await search.fill("ADMIN.importData");
	await expect(field).toHaveValue("Import CSV");
	await search.clear();
	await expect(
		page.getByRole("button", { name: "admin", exact: true }),
	).toBeVisible();
	await search.fill("Import CSV");
	await expect(field).toBeVisible();
	await page.getByRole("button", { name: tr.admin.saveChanges }).click();
	await expect.poll(() => saved.en?.admin.importData).toBe("Import CSV");
	expect(saved.de.admin.importData).toBe(tr.admin.importData);
	expect(saved.en.childData.newChildHeading).toBe(
		english.childData.newChildHeading,
	);
});
