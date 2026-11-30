import {test,expect} from "@playwright/test";

test("minimum purchase includes brokerage and each result receives the full budget",async({page})=>{
  await page.goto("/screen");
  await expect(page.getByText("Demo Data — Not Real Market Prices.")).toBeVisible();
  const budget=page.getByLabel("Budget (PKR)",{exact:true});
  const submit=page.getByRole("button",{name:"Find affordable companies"});
  await budget.fill("141.85");
  await page.getByLabel("Minimum whole shares").fill("6");
  await submit.click();
  await expect(page.getByRole("status")).toHaveText("0 affordable alternatives");
  await budget.fill("141.86");
  await submit.click();
  await expect(page.getByRole("status")).toHaveText("1 affordable alternative");
  await page.locator("summary").first().click();
  await expect(page.getByText("Cash remaining 0.00")).toBeVisible();
  await page.getByLabel("Customize fees").check();
  await page.getByLabel("Minimum brokerage (PKR)").fill("0");
  await page.getByLabel("Brokerage (%)",{exact:true}).fill("0");
  await budget.fill("143");
  await submit.click();
  await expect(page.getByRole("status")).toHaveText("2 affordable alternatives");
  await page.getByLabel("Verified Shariah-compliant companies only").check();
  await submit.click();
  await expect(page.getByText(/Verified classifications are unavailable/)).toBeVisible();
});


test("historical evidence changes with risk and lookback",async({page})=>{
  await page.goto("/screen");
  await page.getByLabel("Budget (PKR)",{exact:true}).fill("10000");
  await page.getByLabel("Risk preference").selectOption("Low");
  const submit=page.getByRole("button",{name:"Find affordable companies"});
  await submit.click();
  const first=page.locator("summary").first();
  await expect(first).toContainText("Low risk");
  await first.click();
  await expect(page.getByRole("heading",{name:"Historical evidence"}).first()).toBeVisible();
  await expect(page.getByText("No news provider approved.").first()).toBeVisible();
  await page.getByLabel("Timeframe").selectOption("3 months");
  await submit.click();
  await expect(page.getByText(/Required daily observations: 64/)).toBeVisible();
});

test("five alternatives show round-trip outcomes and sector evidence",async({page})=>{
  await page.goto("/screen");
  await page.getByLabel("Budget (PKR)",{exact:true}).fill("1000");
  await page.getByRole("button",{name:"Find affordable companies"}).click();
  await expect(page.getByRole("status")).toHaveText("5 affordable alternatives");
  await expect(page.getByText("Shared sector: Utilities.")).toBeVisible();
  await expect(page.getByText("Unknown sector: DEMO005.")).toBeVisible();
  await page.locator("summary").first().click();
  await page.getByRole("link",{name:"Open company detail"}).first().click();
  await expect(page.getByRole("heading",{name:/Fictional company DEMO001/})).toBeVisible();
  const response=await page.request.post("/api/recommendations",{data:{budget:"1000",minimum_shares:1,timeframe:"1 month"}});
  const expected=(await response.json()).candidates[0].scenarios.cases;
  const rows=page.locator("tbody tr");
  await expect(rows).toHaveCount(3);
  for(let i=0;i<3;i++){
    const amount=Number(expected[i].profit_loss).toLocaleString("en-PK",{minimumFractionDigits:2,maximumFractionDigits:2});
    await expect(rows.nth(i).locator("td").nth(2)).toHaveText(amount);
  }
  const slider=page.getByRole("slider");
  await slider.focus();
  await slider.press("Home");
  await expect(page.locator("output")).toContainText("5 Jan 2026");
  await page.getByRole("link",{name:"Back to all alternatives"}).click();
  await expect(page.getByRole("status")).toHaveText("5 affordable alternatives");
});
