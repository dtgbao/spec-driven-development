import { expect, test } from "@playwright/test";

test("a member checks out a book", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Member").fill("m1");
  await page.getByLabel("Book").selectOption({ label: "Dune" });
  await page.getByRole("button", { name: "Check out" }).click();
  await expect(page.getByRole("alert")).toContainText("is due on");
});
