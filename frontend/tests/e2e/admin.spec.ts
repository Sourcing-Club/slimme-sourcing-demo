import { expect, test } from "@playwright/test";
import { testErrorLog } from "@/mocks/data";
import { admin, expectNoHorizontalScroll, login } from "./helpers";

// Scherm 8 (featurekaart scherm-8-beheer).
test.describe("Beheer", () => {
  test("een beheerder opent het beheer en ziet alle onderdelen", async ({ page }) => {
    await login(page, admin);
    await page.getByRole("link", { name: "Beheer" }).click();

    await expect(page).toHaveURL(/\/admin$/);
    for (const title of [
      "Status van de onderdelen",
      "Goedgekeurd per week (modeldrift)",
      "Laatste fouten",
      "Exports van kandidatenlijsten",
    ]) {
      await expect(page.getByRole("heading", { level: 2, name: title })).toBeVisible();
    }
    // De fouten tonen een foutcode (correlationId), geen persoonsgegevens.
    await expect(page.getByText(testErrorLog[0].correlationId)).toBeVisible();
    await expectNoHorizontalScroll(page);
  });

  test("een recruiter ziet geen link naar beheer", async ({ page }) => {
    await login(page);

    await expect(page.getByRole("button", { name: "Uitloggen" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Beheer" })).toHaveCount(0);
  });
});
