import { expect, test } from "@playwright/test";
import { login } from "./utils";

test("/admin - Questions on Children : New child question can be added, and appears on the create child form", async ({
	page,
	isMobile,
}) => {
	await login(page, "admin@mondey.de", "admin");
	await expect(
		page.getByText("Wählen sie ein Kind zur Beobachtung aus"),
	).toBeVisible();

	// add a new child question in the admin interface
	if (isMobile) {
		await page.getByTestId("mobile-app-navbar").click(); // open the sidebar.
	}
	await page.getByRole("link", { name: "Administration" }).click();
	await page.locator('button:has-text("Fragen über Kind")').click();

	const childQuestionText = `question-${crypto.randomUUID()}`;

	await page.locator('button:has-text("Hinzufügen")').click();
	await page.getByTestId("text-question-input-de").fill(childQuestionText);
	await page.getByTestId("visibility-checkbox").setChecked(true);

	await page.getByTestId("questionTypeSelect").click();
	await page.selectOption('[data-testid="questionTypeSelect"]', {
		label: "Text",
	});

	await page.locator('button:has-text("Änderungen speichern")').click();
	await expect(page.getByText("Fragen über Kind")).toHaveCount(2);
	await expect(page.getByText(childQuestionText)).toBeVisible();

	// go to child gallery to see new question
	await page.goto("/children");
	await page.getByRole("link", { name: "Kind hinzufügen" }).click();
	await expect(page.getByText(childQuestionText)).toBeVisible();
});

test("Cancel discards new and edited questions without writing to the API", async ({
	page,
}) => {
	await login(page, "admin@mondey.de", "admin");
	await expect(
		page.getByRole("link", { name: "Kind hinzufügen" }),
	).toBeVisible();
	const writes: string[] = [];
	page.on("request", (request) => {
		if (request.method() !== "GET" && request.url().includes("-questions/")) {
			writes.push(request.url());
		}
	});
	for (const tab of ["child-questions", "user-questions"]) {
		// Seed a hidden question, since the test database can have none.
		const original = `original-${crypto.randomUUID()}`;
		const response = await page.request.post(`/api/admin/${tab}/`, {
			data: {
				id: 0,
				component: "textarea",
				text: { de: { question: original } },
			},
		});
		expect(response.ok()).toBeTruthy();
		await page.goto(`/admin?tab=${tab}`);
		const input = page.getByTestId("text-question-input-de");
		await page.getByRole("button", { name: "Hinzufügen" }).click();
		await input.fill("Cancelled creation");
		await page.keyboard.press("Escape");
		await expect(input).toBeHidden();
		await page
			.getByRole("row")
			.filter({ hasText: original })
			.getByRole("button", { name: "Bearbeiten" })
			.click();
		await input.fill("Cancelled edit");
		await page.getByTestId("cancelButton").click();
		await expect(input).toBeHidden();
		await expect(page.getByText(original, { exact: true })).toBeVisible();
		await expect(page.getByText(/Cancelled (edit|creation)/)).toHaveCount(0);
	}
	expect(writes).toEqual([]);
});
