import { test, expect } from '@playwright/test';

async function demo(page) {
  await page.goto('/login');
  await page.getByRole('button',{name:'Explore demo',exact:true}).click();
  await expect(page).toHaveURL('/app');
}
async function scanSample(page,type = 'bank') {
  await page.getByRole('link',{name:'New scan',exact:true}).first().click();
  await page.getByLabel('Example type').selectOption(type);
  await page.getByRole('button',{name:'Load a sample',exact:true}).click();
  await page.getByRole('button',{name:'Review & analyse message'}).click();
  await expect(page.getByRole('dialog')).toBeVisible();
  await expect(page.getByRole('button',{name:'Confirm & analyse'})).toBeDisabled();
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Confirm & analyse'}).click();
  await expect(page.getByRole('heading',{name:'Your security report.'})).toBeVisible();
}

test('landing, mobile layout, theme, language, and navigation',async ({page}) => {
  const errors=[]; page.on('pageerror',e=>errors.push(e.message));
  await page.goto('/');
  await expect(page.getByRole('heading',{level:1})).toContainText('Detect scams before');
  await page.getByRole('button',{name:'Artificial urgency',exact:true}).click();
  await expect(page.locator('.preview-privacy')).toContainText('A tight deadline');
  await page.screenshot({path:'test-artifacts/landing-desktop.png',fullPage:true});
  await page.getByLabel('Switch color theme').click();
  await expect(page.locator('html')).toHaveAttribute('data-theme','light');
  await page.getByLabel('Interface language').selectOption('kn');
  await expect(page.locator('html')).toHaveAttribute('lang','kn');
  await expect(page.getByRole('heading',{level:1})).toContainText('ವಂಚನೆಗಳನ್ನು');
  await page.locator('.language-selector select').selectOption('en');
  await page.setViewportSize({width:390,height:844});
  await page.getByLabel('Switch color theme').click();
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth',390);
  await page.screenshot({path:'test-artifacts/landing-mobile.png',fullPage:true});
  await page.getByRole('button',{name:'Open navigation'}).click();
  await page.getByRole('link',{name:'Safety guide',exact:true}).first().click();
  await expect(page.getByRole('heading',{level:1})).toHaveText('Knowledge is a powerful shield.');
  expect(errors).toEqual([]);
});
test('demo scan, evidence, download, explicit saving, charts, filters and deletion',async ({page}) => {
  const errors=[]; page.on('pageerror',e=>errors.push(e.message));
  await demo(page);
  await expect(page.getByText('Your first step to a safer inbox.')).toBeVisible();
  await scanSample(page);
  await page.getByRole('button',{name:'2 hours',exact:true}).click();
  await expect(page.getByRole('status').filter({hasText:'A tight deadline'})).toBeVisible();
  const download = page.waitForEvent('download');
  await page.getByRole('button',{name:'Download report'}).click();
  expect((await download).suggestedFilename()).toMatch(/ScamShield.*\.txt$/);
  await page.getByRole('button',{name:'Save report with consent'}).click();
  await expect(page.getByRole('button',{name:'Save',exact:true})).toBeDisabled();
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Save',exact:true}).click();
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await page.getByRole('link',{name:'Overview',exact:true}).click();
  await expect(page.locator('.stat-total>strong')).toHaveText('1');
  await page.screenshot({path:'test-artifacts/dashboard-desktop.png',fullPage:true});
  await page.getByRole('link',{name:'Scan history',exact:true}).click();
  await expect(page.locator('tbody tr')).toHaveCount(1);
  await page.getByLabel('Filter by risk').selectOption('low');
  await expect(page.getByText('No reports match these filters.')).toBeVisible();
  await page.getByRole('button',{name:'Reset filters'}).click();
  await page.getByRole('button',{name:'Delete:',exact:false}).click();
  await page.getByRole('dialog').getByRole('button',{name:'Delete',exact:true}).click();
  await expect(page.getByText('Nothing saved. Nothing assumed.')).toBeVisible();
  expect(errors).toEqual([]);
});
test('privacy masking, invalid demo input, URL tab, screenshot validation, and preferences',async ({page}) => {
  await demo(page);
  await page.getByRole('link',{name:'New scan',exact:true}).first().click();
  await page.getByLabel('Paste your message').fill('My OTP is 123456. Contact user@example.com or +91 9876543210.');
  await page.getByRole('button',{name:'Review & analyse message'}).click();
  const sanitized=page.getByLabel('Sanitized text · editable');
  await expect(sanitized).not.toHaveValue(/123456|user@example.com|9876543210/);
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Confirm & analyse'}).click();
  await expect(page.getByRole('alert')).toContainText('Demo mode analyses the provided examples only');
  await page.getByRole('dialog').getByLabel('Close',{exact:true}).click();
  await page.getByRole('tab',{name:'URL scanner'}).click();
  await page.getByLabel('Suspicious URL',{exact:true}).fill('javascript:alert(1)');
  await expect(page.getByRole('button',{name:'Review & analyse URL'})).toBeDisabled();
  await page.getByRole('button',{name:'Load a sample'}).click();
  await expect(page.getByText('secure-bank-verify.example',{exact:true})).toBeVisible();
  await page.getByRole('tab',{name:'Screenshot scanner'}).click();
  await page.locator('input[type=file]').setInputFiles({name:'bad.svg',mimeType:'image/svg+xml',buffer:Buffer.from('<svg/>')});
  await expect(page.getByRole('alert').last()).toContainText('Choose a PNG');
  await page.getByRole('link',{name:'Privacy center',exact:true}).first().click();
  await page.getByRole('switch',{name:'Allow cloud analysis',exact:true}).click();
  await expect(page.getByRole('switch',{name:'Allow cloud analysis',exact:true})).toHaveAttribute('aria-checked','false');
  const stored=await page.evaluate(()=>Object.fromEntries(Object.entries(localStorage)));
  expect(Object.keys(stored).every(k=>/^scamshield-(cloud|theme|storage|language)$/.test(k))).toBeTruthy();
  expect(JSON.stringify(stored)).not.toMatch(/123456|user@example.com|9876543210/);
});
test('protected pages, registration validation, missing routes, and mobile app navigation',async ({page}) => {
  await page.goto('/app/history'); await expect(page).toHaveURL('/login');
  await page.getByRole('link',{name:'Create account',exact:true}).click();
  await page.getByRole('button',{name:'Create account',exact:true}).click();
  await expect(page.getByRole('alert')).toContainText('Check your name');
  await demo(page);
  await page.setViewportSize({width:390,height:844});
  await page.getByRole('button',{name:'Open navigation'}).click();
  await page.getByRole('link',{name:'Text scanner',exact:true}).click();
  await expect(page.getByRole('tab',{name:'Text scanner'})).toHaveAttribute('aria-selected','true');
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth',390);
  await page.screenshot({path:'test-artifacts/scanner-mobile.png',fullPage:true});
  await page.getByRole('button',{name:'Open navigation'}).click();
  await page.getByRole('link',{name:'Profile',exact:true}).click();
  await expect(page.getByText('This is a demo identity, not an authenticated account.')).toBeVisible();
  await page.goto('/missing-page'); await expect(page.getByText('This page wandered off.')).toBeVisible();
});

test('English and Kannada workspace pages fit mobile and tablet widths',async ({page}) => {
  test.setTimeout(60000);
  await demo(page);
  for(const language of ['en','kn']) {
    await page.locator('.language-selector select').selectOption(language);
    for(const path of ['/app','/app/scan/text','/app/scan/url','/app/scan/screenshot','/app/history','/app/safety','/app/privacy','/app/profile']) {
      await page.setViewportSize({width:1280,height:900});
      await page.locator(`.sidebar a[href="${path}"]`).click();
      await expect(page.locator('h1')).toBeVisible();
      for(const width of [320,768]) {
        await page.setViewportSize({width,height:900});
        const overflow=await page.evaluate(()=>[...document.querySelectorAll('body *')].filter(el=>el.getBoundingClientRect().right>innerWidth+.5).slice(0,8).map(el=>({tag:el.tagName,class:el.className,right:el.getBoundingClientRect().right})));
        await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth),{message:`${language} ${path}: ${JSON.stringify(overflow)}`}).toBeLessThanOrEqual(width);
      }
    }
  }
});

test('OCR extracts an uploaded image locally and never uploads the screenshot',async ({page}) => {
  test.setTimeout(120000);
  const apiRequests=[];
  await demo(page);
  // Authentication bootstrap may contact the configured backend before entering demo.
  // Capture the image-selection/OCR interval itself; it must perform zero API requests.
  page.on('request',request=>{if(new URL(request.url()).pathname.startsWith('/api/')) apiRequests.push(request);});
  await page.getByRole('link',{name:'Screenshot scanner',exact:true}).click();
  const image=await page.evaluate(()=>{const canvas=document.createElement('canvas');canvas.width=1000;canvas.height=220;const ctx=canvas.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,1000,220);ctx.fillStyle='black';ctx.font='40px Arial';ctx.fillText('Never share your OTP or password.',35,85);ctx.fillText('Verify the request with your bank.',35,150);return canvas.toDataURL('image/png').split(',')[1];});
  await page.locator('input[type=file]').setInputFiles({name:'ocr-test.png',mimeType:'image/png',buffer:Buffer.from(image,'base64')});
  await page.getByRole('button',{name:'Extract text locally'}).click();
  await expect(page.getByLabel('Extracted text — review and correct')).toHaveValue(/Never share your OTP or password/i,{timeout:100000});
  await page.getByRole('combobox',{name:'Content language',exact:true}).selectOption('kn');
  await page.getByRole('button',{name:'Extract text locally'}).click();
  await expect(page.getByLabel('Extracted text — review and correct')).toBeEnabled({timeout:30000});
  await expect(page.getByLabel('Extracted text — review and correct')).toHaveValue(/Never share your OTP or password/i);
  expect(apiRequests).toHaveLength(0);
});
