import {expect, test} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.use({baseURL:'http://127.0.0.1:8798'});

test('review personal wins, render a recap and reuse its snapshot',async({page})=>{
  await page.goto('/?token=e2e-token');
  await page.getByRole('link',{name:'Year in Review'}).click();
  await page.getByLabel('Project or team').fill('Studio');
  await page.getByLabel('Personal highlights').fill('First release\n• Our first meetup');
  await page.getByRole('button',{name:'Review highlights'}).click();
  await expect(page.getByLabel('Supporting text 2')).toHaveValue('Our first meetup');
  await page.getByLabel('Supporting text 2').fill('Our first conference');
  await page.getByLabel('Remove moment 1').click();
  await expect(page.getByLabel('Include the Mr.D')).not.toBeChecked();
  await page.getByLabel('Video format').selectOption('1:1');
  await page.getByRole('button',{name:'Create year in review'}).click();
  await expect(page.getByRole('heading',{name:'Your video is ready.'})).toBeVisible({timeout:20000});
  await page.getByRole('button',{name:'Edit highlights and make a new video'}).click();
  await expect(page.getByLabel('Supporting text 1')).toHaveValue('Our first conference');
  await expect(page.getByLabel('Video format')).toHaveValue('1:1');
});

for (const theme of ['light','dark']) test('accessible recap sources and review in '+theme,async({page})=>{
  await page.addInitScript(v=>localStorage.setItem('reelhive-theme',v),theme);
  await page.setViewportSize({width:theme==='light'?1440:390,height:900});
  await page.goto('/recap?token=e2e-token');
  await page.getByLabel('Personal highlights').fill('Team day');
  for(const step of ['sources','review']){
    if(step==='review'){
      await page.getByRole('button',{name:'Review highlights'}).click();
      await expect(page.getByLabel('Supporting text 1')).toBeVisible();
    }
    await page.screenshot({path:test.info().outputPath(step+'.png'),fullPage:true});
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
    const axe=await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa']).analyze();
    expect(axe.violations.map(v=>[v.id,v.nodes[0]?.target])).toEqual([]);
  }
});
