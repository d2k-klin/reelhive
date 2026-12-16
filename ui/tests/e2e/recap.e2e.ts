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

test('customize the showcase, change images, preview the score and switch off both tracks',async({page})=>{
  await page.goto('/recap?token=e2e-token');
  await page.getByLabel('Personal highlights').fill('Shipped it\nMet our readers');
  await page.getByRole('button',{name:'Review highlights'}).click();
  await expect(page.getByLabel('Video format')).toHaveValue('16:9');
  await expect(page.getByLabel('Template',{exact:true})).toHaveValue('showcase');
  await page.getByLabel('Background music',{exact:true}).selectOption('lifewave-2k.mp3');
  await expect(page.getByLabel('Preview music')).toHaveAttribute('src',/lifewave-2k.mp3/);
  await page.getByLabel('Narrator note 1',{exact:true}).fill('Keep going.');
  await page.getByLabel('Move moment 1 down').click();
  await expect(page.getByLabel('Narrator note 2',{exact:true})).toHaveValue('Keep going.');
  const sample=await page.locator('.recap-cover').screenshot();
  await page.getByLabel('Add image to moment 1').setInputFiles({name:'sample.png',mimeType:'image/png',buffer:sample});
  await expect(page.getByLabel('Remove image 1 from moment 1')).toBeVisible();
  await page.getByLabel('Template',{exact:true}).selectOption('classic');
  await expect(page.getByLabel('Remove image 1 from moment 1')).toHaveCount(0);
  await page.getByLabel('Template',{exact:true}).selectOption('showcase');
  await page.getByLabel('Remove image 1 from moment 1').click();
  await page.getByLabel('Background music',{exact:true}).selectOption('');
  await expect(page.getByLabel('Preview music')).toHaveCount(0);
  await page.getByLabel('Motivational narrator').uncheck();
  await expect(page.getByText(/Silent export/)).toBeVisible();
});

test('repository setup passes the selected year, optional web previews and hosted activity',async({page})=>{
  await page.goto('/recap?token=e2e-token');
  await page.getByLabel('Year',{exact:true}).fill('2023');
  await page.getByLabel('Git projects').fill('/projects/atlas');
  await expect(page.getByLabel('Capture missing screenshots')).toBeChecked();
  const gh=page.getByLabel('Read releases and Actions');
  await expect(gh).not.toBeChecked();
  await gh.check();
  await page.getByLabel('Public project website').fill('https://atlas.example');
  await page.getByText('Direct demo links (optional)').click();
  await page.getByLabel('Product links',{exact:true}).fill('Demo=https://demo.example/');
  await page.route('**/api/recaps/analyze',async route=>{
    const data=route.request().postDataJSON();
    expect(data).toMatchObject({year:2023,capture:true,site_url:'https://atlas.example',
      product_urls:['Demo=https://demo.example/'],activity:true,github_stats:true});
    await route.fulfill({json:{year:2023,project:'Atlas',moments:[{headline:'25',subline:'workflow runs',note:''}],
      template:'showcase',format:'16:9',music:null,narrator:false,voice:'af_heart',opening_note:'',closing_note:'',
      thanks:'Thanks!',toast:'Cheers!',analysis_notes:['Demo · live page','Atlas · 22 of 25 GitHub Actions runs succeeded']}});
  });
  await page.getByRole('button',{name:'Review highlights'}).click();
  await page.getByText('Source checks (2)').click();
  await expect(page.getByText('Demo · live page')).toBeVisible();
  await expect(page.getByText(/22 of 25 GitHub Actions/)).toBeVisible();
  await expect(page.getByLabel('Supporting text 1')).toHaveValue('workflow runs');
});
