import {expect,test} from "@playwright/test";

test("homepage screens a budget and switches stored price history",async({page})=>{
  await page.goto("/");
  await page.getByLabel("Budget (PKR)").fill("1000");
  await page.getByRole("button",{name:"Find affordable companies"}).click();
  await expect(page.getByText("5 affordable alternatives",{exact:true})).toBeVisible();
  await page.getByLabel("Chart range").selectOption("63");
  await page.getByRole("combobox",{name:"Company",exact:true}).selectOption("DEMO002");
  const chart=page.getByRole("heading",{name:"Closing prices"}).locator("..");
  await expect(chart.getByRole("img")).toHaveAccessibleName(/DEMO002 daily closes/);
  await expect(chart.getByRole("slider")).toHaveAttribute("max","59");
});


