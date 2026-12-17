import { expect, test } from "@playwright/test";

test("complete CareerPilot AI user journey (auth -> onboarding -> search -> agent -> tracker)", async ({
  page,
}) => {
  // 1. Landing page renders and interactive demo works
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Career discovery built on grounded retrieval/i })).toBeVisible();
  await page.getByRole("button", { name: /Run Search/i }).click();

  // 2. Sign up (local dev mode)
  await page.goto("/signup");
  await page.getByPlaceholder("Ayush Bhushan").fill("Playwright Tester");
  await page.getByPlaceholder("you@example.com").fill("pw-e2e@careerpilot.local");
  await page.getByRole("button", { name: /Create Account/i }).click();

  // 3. Onboarding
  await page.waitForURL("**/onboarding");
  await page.getByRole("button", { name: /Save & Continue to Dashboard/i }).click();
  await page.waitForURL("**/dashboard");

  // 4. Job discovery search & save
  await page.goto("/jobs");
  await page.getByLabel("Job search input").fill("AI chatbot development internship");
  await expect(page.getByText(/Demo Listing/i).first()).toBeVisible();
  await page.getByRole("button", { name: "Save" }).first().click();

  // 5. AI Agent follow-up conversation
  await page.goto("/agent");
  await page.getByLabel("Message AI Career Agent").fill("Find AI internships in Delhi");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText(/matching opportunity/i).first()).toBeVisible({ timeout: 20_000 });

  await page.getByLabel("Message AI Career Agent").fill("Only remote ones");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText("work_mode: remote")).toBeVisible({ timeout: 20_000 });

  // 6. Recommendations, Saved Jobs & Tracker
  await page.goto("/recommendations");
  await expect(page.getByText(/heuristic fit/i).first()).toBeVisible();

  await page.goto("/saved");
  await page.getByRole("button", { name: /Add to Tracker/i }).first().click();

  await page.goto("/tracker");
  await expect(page.getByText("Progress Breakdown")).toBeVisible();

  // 7. Delete conversation history
  await page.goto("/history");
  await page.getByRole("button", { name: /Delete/i }).first().click();
});
