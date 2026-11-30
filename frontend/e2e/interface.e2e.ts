import AxeBuilder from "@axe-core/playwright";
import {expect,test} from "@playwright/test";

for(const width of [360,768,1440]){
  test(`research workflow and accessibility at ${width}px`,async({page})=>{
    test.setTimeout(120000);
    await page.setViewportSize({width,height:900});
    await page.goto("/");
    for(const theme of ["light","dark"]){
      await page.getByLabel("Theme").selectOption(theme);
      for(const path of ["/","/inventory","/screen","/performance"]){
        await page.goto(path);
        await expect(page.getByLabel("Theme")).toHaveValue(theme);
        await expect(page.getByText("Demo Data — Not Real Market Prices.",{exact:true})).toBeVisible();
        if(path==="/screen"){
          await page.getByLabel("Budget (PKR)").fill("1000");
          await page.getByRole("button",{name:"Find affordable companies"}).click();
          await expect(page.getByRole("status")).toHaveText("5 affordable alternatives");
          await page.locator("summary").first().click();
        }
        if(path==="/performance") await page.getByText("Weekly trades and realized ranks").click();
        expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
        const audit=await new AxeBuilder({page}).withTags(["wcag2a","wcag2aa","wcag21a","wcag21aa"]).analyze();
        expect(audit.violations.map(v=>({rule:v.id,targets:v.nodes.map(n=>n.target)}))).toEqual([]);
      }
    }
  });
}

