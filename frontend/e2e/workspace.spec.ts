import { test, expect } from "@playwright/test";
import fs from "node:fs";
test("private document workflow on desktop and mobile", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  const shot = async (name: string) => {
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({
      path: "../docs/screens/" + name + ".png",
      animations: "disabled",
    });
  };
  await shot("landing");
  await page.setViewportSize({ width: 390, height: 844 });
  await shot("phone");
  await expect
    .poll(() => page.evaluate(() => document.body.scrollWidth))
    .toBeLessThanOrEqual(390);
  await page.setViewportSize({ width: 1440, height: 940 });
  await page.getByText("Create workspace").click();
  await page.getByLabel("Full name").fill("Demo Reader");
  await page.getByLabel("Email address").fill("reader@example.org");
  await page.getByLabel("Password").fill("SyntheticDemo123");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByText("Recent uploads")).toBeVisible();
  await page
    .getByLabel("Choose documents")
    .setInputFiles(
      ["invoice", "policy", "agreement"].map((n) => ({
        name: n + ".txt",
        mimeType: "text/plain",
        buffer: fs.readFileSync("../docs/samples/" + n + ".txt"),
      })),
    );
  await expect(page.getByText("Completed", { exact: true })).toHaveCount(3, {
    timeout: 105000,
  });
  await page.mouse.move(0, 0);
  await page.waitForTimeout(1500);
  await shot("dashboard");
  await page.getByText("invoice.txt", { exact: true }).first().click();
  await expect(page.getByText("Edit & export")).toBeVisible();
  await page.getByText("Edit & export").click();
  await expect(page.getByLabel("invoice number")).toHaveValue("INV-019");
  await page.getByLabel("vendor name").fill("Lakeview");
  await page.getByText("Save changes").click();
  await expect(page.getByRole("button", { name: "JSON" })).toBeEnabled();
  const file = page.waitForEvent("download");
  await page.getByRole("button", { name: "JSON" }).click();
  expect((await file).suggestedFilename()).toBe("fields.json");
  await page.getByRole("link", { name: "AI chat" }).click();
  await page
    .getByLabel("Ask your documents")
    .fill("What is the total amount on the invoice?");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await expect(page.locator(".assistant").last()).toContainText("210");
  await page.locator(".assistant summary").first().click();
  await page.waitForTimeout(4200);
  await shot("chat");
  await page.getByRole("link", { name: "Open source" }).first().click();
  await expect(page.locator(".paper-text")).toContainText("INV-019");
  await page.getByRole("link", { name: "Search", exact: true }).click();
  await page.getByLabel("Question or keywords").fill("staff holidays");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.locator(".result").first()).toContainText("policy");
  await page.getByText("Model analytics", { exact: true }).first().click();
  await expect(page.getByText("Confusion matrix")).toBeVisible();
  await page.getByLabel("Toggle theme").click();
  await page.reload();
  await expect(page.locator("html")).toHaveClass("dark");
  await expect(page.locator("html")).toHaveCSS("background-color", "rgb(0, 0, 0)");
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByText("Confusion matrix")).toBeVisible();
  await expect
    .poll(() => page.evaluate(() => document.body.scrollWidth))
    .toBeLessThanOrEqual(390);
  await shot("analytics-mobile");
  await page.getByLabel("Open menu").click();
  await page.getByRole("link", { name: "Documents", exact: true }).click();
  await expect(page.getByText("invoice.txt")).toBeVisible();
  await shot("library-mobile");
  await page.getByLabel("Open menu").click();
  await page.getByLabel("Log out").click();
  await expect(page.getByText("Welcome back")).toBeVisible();
  await expect(page.locator(".auth")).toHaveCSS("background-color", "rgb(0, 0, 0)");
  await page.goto("/");
  await expect(page.locator(".hero-bg")).toHaveCSS("background-color", "rgb(0, 0, 0)");
  await page.getByLabel("Toggle theme").click();
  await expect(page.locator("html")).toHaveCSS("background-color", "rgb(248, 250, 252)");
  expect(errors).toEqual([]);
});
