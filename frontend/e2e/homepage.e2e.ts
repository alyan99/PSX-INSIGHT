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
  const slider=chart.getByRole("slider");
  await expect(slider).toHaveAttribute("max","59");
  const graph=chart.getByRole("img");
  const bounds=await graph.boundingBox();
  if(!bounds) throw new Error("Chart missing");
  await graph.hover({position:{x:bounds.width*0.2,y:bounds.height/2}});
  await expect(slider).toHaveValue("0");
  await slider.focus();
  await slider.press("End");
  await expect(slider).toHaveValue("59");
  await expect(slider).toHaveAttribute("aria-valuetext",/27 Mar 2026 · PKR [\d,]+\.\d{2}/);
});


