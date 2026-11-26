import { expect, test } from "@playwright/test";
import { admin, expectLoadedWithoutErrors, login } from "./helpers";

// Scherm 8 met de echte backend: alle drie de onderdelen laden zonder fout.
test("een beheerder ziet de status en de logboeken uit de backend", async ({ page }) => {
  await login(page, admin);
  await page.getByRole("link", { name: "Beheer" }).click();

  await expect(page).toHaveURL(/\/admin$/);
  await expect(page.getByRole("heading", { level: 3, name: "Systeem" })).toBeVisible();
  await expectLoadedWithoutErrors(page);
});
