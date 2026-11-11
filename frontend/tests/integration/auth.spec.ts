import { expect, test } from "@playwright/test";
import { login, recruiter, seedPassword } from "./helpers";

// Scherm 1 met de echte backend: sessiecookie, rem op inloggen, 401 en 403 (testplan R2, R3; OWASP A01).
test.describe("Inloggen en rechten", () => {
  test("geeft bij een onbekend e-mailadres dezelfde melding als bij een fout wachtwoord", async ({ page }) => {
    await page.goto("/login");
    // Elke run een nieuw adres: de backend telt mislukte pogingen per e-mailadres (rem, featurekaart 1).
    await page.getByLabel("E-mailadres").fill(`onbekend-${Date.now()}@example.org`);
    await page.getByLabel("Wachtwoord").fill("fout-wachtwoord");
    await page.getByRole("button", { name: "Inloggen" }).click();

    await expect(page.getByRole("alert").filter({ hasText: "E-mailadres of wachtwoord klopt niet" })).toBeVisible();
  });

  test("bewaart de sessie in een HttpOnly-cookie die herladen overleeft; uitloggen maakt hem ongeldig", async ({
    page,
    context,
    request,
  }) => {
    await login(page);

    const session = (await context.cookies()).find((cookie) => cookie.name === "sourcing_session");
    expect(session).toMatchObject({ httpOnly: true, sameSite: "Lax" });
    // R3: JavaScript (en dus een XSS-aanval) kan de sessie niet lezen.
    expect(await page.evaluate(() => document.cookie)).not.toContain(session!.value);
    expect(await page.evaluate(() => localStorage.length)).toBe(0);

    await page.reload();
    await expect(page.getByText(`Ingelogd als ${recruiter.email}`)).toBeVisible();

    await page.getByRole("button", { name: "Uitloggen" }).click();
    await expect(page).toHaveURL(/\/login$/);
    await page.goto("/searches");
    await expect(page).toHaveURL(/\/login$/);

    // De browser wist de cookie zelf. Of de backend de sessie echt beëindigt, zie je pas met de oude cookie.
    const after = await request.get("/api/v1/searches", { headers: { Cookie: `sourcing_session=${session!.value}` } });
    expect(after.status()).toBe(401);
  });

  test("geeft zonder sessie 401 als problem+json met foutcode", async ({ request }) => {
    const response = await request.get("/api/v1/searches");

    expect(response.status()).toBe(401);
    expect(response.headers()["content-type"]).toContain("application/problem+json");
    expect(await response.json()).toHaveProperty("correlationId");
  });

  test("weigert inloggen vanaf een andere website (CSRF)", async ({ request }) => {
    const response = await request.post("/api/v1/auth/login", {
      headers: { Origin: "https://andere-site.example" },
      data: { email: recruiter.email, password: seedPassword() },
    });

    expect(response.status()).toBe(403);
  });

  test("geeft een recruiter geen toegang tot de gegevens van beheer (403)", async ({ page }) => {
    await login(page);

    const response = await page.request.get("/api/v1/admin/errors");

    expect(response.status()).toBe(403);
  });
});
