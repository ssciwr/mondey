import { expect, test } from "@playwright/test";
import { login } from "./utils";

test("/login : A non-existing user account cannot login", async ({ page }) => {
	await login(page, "fakeUsername@test.com", "8n408sdnk2349");
	await expect(page.getByText(/Fehler/i)).toBeVisible();
	await expect(
		page.getByText(/Ungültige E-Mail-Adresse oder ungültiges/i),
	).toBeVisible();
	await expect(page.getByText(/LOGIN_BAD_CREDENTIALS/i)).toHaveCount(0);
});

test("/login : login as valid user", async ({ page, isMobile }) => {
	await login(page, "user@mondey.de", "user");
	if (!isMobile) {
		await expect(page.getByText(/user@mondey.de/i)).toBeVisible();
		await expect(page.getByText(/Research/i)).toHaveCount(0);
		await expect(page.getByText(/Admin/i)).toHaveCount(0);
	}
	await expect(page.getByText(/userChild1/i)).toBeVisible();
});

test("required profile answers must be filled before opening child registration", async ({
	page,
}) => {
	let answer = "";
	await page.route("**/api/users/user-data-complete/", (route) =>
		route.fulfill({
			contentType: "application/json",
			body: JSON.stringify(answer.trim() !== ""),
		}),
	);
	await page.route("**/api/user-questions/", (route) =>
		route.fulfill({
			json: [
				{
					id: 1,
					component: "textarea",
					required: true,
					text: { de: { question: "Neue Pflichtfrage" } },
				},
			],
		}),
	);
	await page.route("**/api/users/user-answers/", (route) => {
		if (route.request().method() === "PUT") {
			[{ answer }] = route.request().postDataJSON();
		}
		return route.fulfill({
			json: [{ question_id: 1, answer, additional_answer: null }],
		});
	});

	await login(page, "user@mondey.de", "user");
	await expect(page).toHaveURL(/\/userLand\/dataInput\?intendedpath=/);
	await expect(
		page.getByRole("alert").filter({ hasText: /benötigten Felder/ }),
	).toBeVisible();

	await page.goto("/userLand/children/registration");
	await expect(page).toHaveURL(/\/userLand\/dataInput\?intendedpath=/);
	const field = page.getByRole("textbox");
	await expect(field).toBeEditable();
	await field.fill("Antwort");
	await page.getByRole("button", { name: "Abschließen" }).click();
	await expect(page).toHaveURL("/userLand/children/registration");
	await expect(page.getByText("Name des Kindes?")).toBeVisible();
});

test("/login : login as valid researcher", async ({ page, isMobile }) => {
	await login(page, "researcher@mondey.de", "researcher");
	if (!isMobile) {
		await expect(page.getByText(/researcher@mondey.de/i)).toBeVisible();
		await expect(page.getByText(/Research/i)).toBeVisible();
		await expect(page.getByText(/Administration/i)).toHaveCount(0);
	}
});

test("/login : login as valid admin", async ({ page, isMobile }) => {
	await login(page, "admin@mondey.de", "admin");
	if (!isMobile) {
		await expect(page.getByText(/admin@mondey.de/i)).toBeVisible();
		await expect(page.getByText(/Research/i)).toHaveCount(0);
		await expect(page.getByText(/Administration/i)).toBeVisible();
	}
});
