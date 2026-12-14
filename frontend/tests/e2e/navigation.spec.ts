import { expect, test } from "@playwright/test";
import { translationIds as tr } from "#lib/translations.ts";
import { login } from "./utils";

test("reload and history keep the child and continuous observation view", async ({
	page,
}) => {
	const roundRequests: string[] = [];
	page.on("request", (request) => {
		if (/\/(milestone-groups|milestone-answers)\/\d+/.test(request.url())) {
			roundRequests.push(request.url());
		}
	});

	await login(page, "admin@mondey.de", "admin");
	await page.locator('h5:has-text("Emma Johnson")').click();
	const continuous = page.getByRole("button", {
		name: tr.childData.continuousObservationButtonLabel,
	});
	await expect(continuous).toBeVisible();
	const profile = page.url();
	await page.reload();
	await expect(continuous).toBeVisible();
	await expect(
		page.getByRole("heading", { name: /Emma Johnson/ }),
	).toBeVisible();

	await page.locator(`button[aria-roledescription="${tr.admin.edit}"]`).click();
	await expect(page.locator('input[for="Name des Kindes?"]')).toHaveValue(
		"Emma Johnson",
	);
	await page.reload();
	await expect(page.locator('input[for="Name des Kindes?"]')).toHaveValue(
		"Emma Johnson",
	);
	await page.goBack();
	await expect(page).toHaveURL(profile);
	await continuous.click();
	const group = page.locator('h5:has-text("Textlesen")');
	await expect(group).toBeVisible();
	await page.reload();
	await group.click();
	// Both views have the same filter. Wait for the group to open before using it.
	await expect(
		page.getByRole("heading", {
			name: tr.milestone.milestonesThatNeedToBeEditedHint,
		}),
	).toBeVisible();
	await expect(page.locator('nav [aria-current="page"]')).toHaveText(
		"Textlesen",
	);

	await page
		.getByText(tr.milestone.showIncompleteOnly, { exact: true })
		.click();
	const filter = page.getByRole("radio", {
		name: tr.milestone.showIncompleteOnly,
	});
	await expect(filter).toBeChecked();
	await expect(page).toHaveURL(/incomplete=1/);
	await page.reload();
	await expect(filter).toBeChecked();
	const first = page.locator(".main-content h5").first();
	const title = await first.innerText();
	await first.click();
	const milestone = page.getByRole("heading", { level: 2, name: title });
	await expect(milestone).toBeVisible();
	await page.reload();
	await expect(milestone).toBeVisible();
	await page.goBack();
	await expect(filter).toBeChecked();
	await page.goForward();
	await expect(milestone).toBeVisible();
	await page.getByRole("button", { name: tr.milestone.prev }).click();
	await expect(filter).toBeChecked();
	expect(roundRequests).toEqual([]);
});

test("feedback restores the selected completed round after refresh", async ({
	page,
}) => {
	await login(page, "admin@mondey.de", "admin");
	await page.locator('h5:has-text("Emma Johnson")').click();
	await page
		.getByRole("button", { name: tr.childData.feedbackButtonLabel })
		.click();
	const round = page.getByRole("tab").nth(1);
	await round.click();
	await expect(round).toHaveAttribute("aria-selected", "true");
	await expect(page).toHaveURL(/session=\d+/);
	await page.reload();
	await expect(round).toHaveAttribute("aria-selected", "true");
	await page.goBack();
	await expect(page.getByRole("tab").first()).toHaveAttribute(
		"aria-selected",
		"true",
	);
});

test("invalid child links never open a blank registration form", async ({
	page,
}) => {
	await login(page, "user@mondey.de", "user");
	await expect(page.getByText("userChild1")).toBeVisible();
	for (const id of ["bad", "registration", "99999999"]) {
		await page.goto(`/children/${id}`);
		await expect(page).toHaveURL("/children");
		await expect(page.getByText("userChild1")).toBeVisible();
	}
});

test("sign-in returns to the requested admin tab and filters", async ({
	page,
	isMobile,
}) => {
	const destination = "/admin?tab=users&role=admin";
	await page.goto(destination);
	await expect(page).toHaveURL(/\/login\?intendedpath=/);
	await page.fill("#username", "admin@mondey.de");
	await page.fill("#password", "admin");
	await page.getByRole("button", { name: "Absenden" }).click();
	await expect(page).toHaveURL(destination);
	await expect(page.getByTestId("userRoleSelect")).toHaveValue("admin");
	if (isMobile) {
		await page
			.getByRole("combobox", { name: tr.admin.label })
			.selectOption("milestones");
	} else {
		await page
			.getByRole("tab", { name: tr.admin.milestones, exact: true })
			.click();
	}
	await page.getByText("Textlesen", { exact: true }).click();
	const expanded = page.getByText("Formen erkennen", { exact: true });
	await expect(expanded).toBeVisible();
	await page.reload();
	await expect(expanded).toBeVisible();
	await page.goBack();
	await expect(page.getByTestId("userRoleSelect")).toHaveValue("admin");
});

test("old /userLand links go to the same page without the prefix", async ({
	page,
}) => {
	const destination = "/admin?tab=users&role=admin";
	await page.goto(`/userLand${destination}`);
	await expect(page).toHaveURL(
		`/login?${new URLSearchParams({ intendedpath: destination })}`,
	);
	await page.fill("#username", "admin@mondey.de");
	await page.fill("#password", "admin");
	await page.getByRole("button", { name: "Absenden" }).click();
	await expect(page).toHaveURL(destination);
	await page.goto("/userLand/children");
	await expect(page).toHaveURL("/children");
});

test("child deletion requires opening the actions menu and confirming", async ({
	page,
}) => {
	await login(page, "admin@mondey.de", "admin");
	await page.getByRole("heading", { name: "Emma Johnson" }).click();
	const actions = page.getByRole("button", { name: tr.admin.actions });
	await expect(actions).toBeVisible();
	const remove = page.getByText(tr.admin.delete, { exact: true });
	await expect(remove).toBeHidden();
	await actions.click();
	await remove.click();
	await expect(
		page.getByText(tr.childData.deleteChildAreYouSure),
	).toBeVisible();
});

test("closing the expiry warning leaves a sign-in link back to the child", async ({
	page,
}) => {
	await login(page, "admin@mondey.de", "admin");
	await page.route("**/users/children-answers/*", (route) =>
		route.fulfill({ status: 401, json: { detail: "Unauthorized" } }),
	);
	await page.getByRole("heading", { name: "Emma Johnson" }).click();
	const alert = page.getByTestId("alert-modal");
	await expect(alert).toContainText(tr.login.sessionExpiredMessage);
	const signIn = page.getByRole("link", { name: tr.forgotPw.goToLogin });
	await expect(
		page.getByText(tr.login.notLoggedIn, { exact: true }),
	).toHaveCount(0);
	const intendedpath = new URL(page.url()).pathname;
	await page.keyboard.press("Escape");
	await expect(signIn).toBeVisible();
	await signIn.click();
	await expect(page).toHaveURL(
		`/login?${new URLSearchParams({ intendedpath })}`,
	);
});
