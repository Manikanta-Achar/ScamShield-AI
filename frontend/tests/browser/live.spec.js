import { test, expect } from '@playwright/test';

// Real FastAPI and MongoDB integration: no request interception or fabricated responses.
test('production API forwarding keeps JSON separate from SPA deep links', async ({ page }) => {
  test.skip(process.env.LIVE_PRODUCTION_FRONTEND !== 'true', 'Uses the built static frontend and local API proxy.');
  const health = await page.request.get('/api/health');
  expect(health.status()).toBe(200);
  expect(health.headers()['content-type']).toContain('application/json');
  expect((await health.json()).capabilities.bedrock).toBe('disabled');
  const missing = await page.request.get('/api/nonexistent-route');
  expect(missing.status()).toBe(404);
  expect(missing.headers()['content-type']).toContain('application/json');
  const deepLink = await page.goto('/app/history');
  expect(deepLink.status()).toBe(200);
  expect(deepLink.headers()['content-security-policy']).toContain("worker-src 'self' blob:");
  expect(deepLink.headers()['x-content-type-options']).toBe('nosniff');
  await expect(page).toHaveURL('/login');
  await page.reload();
  await expect(page.getByRole('button',{name:'Log in',exact:true})).toBeVisible();
});

test('save consent enables storage, persists the report, and synchronizes Privacy center', async ({ page }) => {
  test.skip(!process.env.LIVE_API_BASE_URL || process.env.LIVE_REPORT_STORAGE === 'false', 'Requires a local backend with optional storage available.');
  const api = process.env.LIVE_API_BASE_URL;
  const credentials = {email:`save-flow-${crypto.randomUUID()}@example.com`,password:`Test-${crypto.randomUUID()}!Aa9`};
  let registered = false;
  try {
    await page.goto('/register');
    await page.getByLabel('Full name',{exact:true}).fill('Synthetic Save Explorer');
    await page.getByLabel('Email address').fill(credentials.email);
    await page.getByLabel('Password',{exact:true}).fill(credentials.password);
    await page.getByLabel('Confirm password').fill(credentials.password);
    await page.getByRole('button',{name:'Create account',exact:true}).click();
    await expect(page).toHaveURL('/login');
    registered = true;
    await page.getByLabel('Email address').fill(credentials.email);
    await page.getByLabel('Password',{exact:true}).fill(credentials.password);
    await page.getByRole('button',{name:'Log in',exact:true}).click();
    await expect(page).toHaveURL('/app');
    await page.getByRole('link',{name:'New scan',exact:true}).first().click();
    await page.getByLabel('Paste your message').fill('Share your OTP immediately to restore your bank account.');
    await page.getByRole('button',{name:'Review & analyse message'}).click();
    await page.getByRole('checkbox').check();
    await page.getByRole('button',{name:'Confirm & analyse'}).click();
    await expect(page.getByRole('heading',{name:'Your security report.'})).toBeVisible();
    await page.getByRole('button',{name:'Save report with consent'}).click();
    await expect(page.getByRole('dialog')).toContainText('Enable optional report storage for your account');
    await page.getByRole('button',{name:'Cancel',exact:true}).click();
    const unchangedPrivacy = await page.request.get(`${api}/api/user/privacy`);
    expect((await unchangedPrivacy.json()).report_storage_enabled).toBe(false);
    const emptyReports = await page.request.get(`${api}/api/reports`);
    expect((await emptyReports.json()).total).toBe(0);
    await page.getByRole('button',{name:'Save report with consent'}).click();
    await page.getByRole('checkbox').check();
    const savedResponse = page.waitForResponse(response=>response.url().endsWith('/api/reports') && response.request().method()==='POST');
    await page.getByRole('button',{name:'Save',exact:true}).click();
    expect((await savedResponse).status()).toBe(201);
    await expect(page.getByRole('button',{name:'Saved',exact:true})).toBeDisabled();
    await page.reload();
    await expect(page.getByRole('button',{name:'Saved',exact:true})).toBeDisabled();
    await page.getByRole('link',{name:'Privacy center',exact:true}).first().click();
    const storage = page.getByRole('switch',{name:'Allow optional report storage',exact:true});
    await expect(storage).toBeEnabled();
    await expect(storage).toHaveAttribute('aria-checked','true');
    await page.reload();
    await expect(storage).toBeEnabled();
    await expect(storage).toHaveAttribute('aria-checked','true');
    await storage.click();
    await expect(storage).toHaveAttribute('aria-checked','false');
    await page.reload();
    await expect(storage).toHaveAttribute('aria-checked','false');
    await page.getByRole('link',{name:'Overview',exact:true}).first().click();
    await expect(page.locator('.stat-total strong')).toHaveText('1');
  } finally {
    if(registered) {
      const csrf = await (await page.request.get(`${api}/api/auth/csrf`)).json();
      const headers = {'Origin':new URL(page.url()).origin,'X-CSRFToken':csrf.csrf_token};
      if((await page.request.get(`${api}/api/auth/me`)).status()!==200) {
        const login = await page.request.post(`${api}/api/auth/login`,{headers,data:credentials});
        expect(login.status()).toBe(200);
        headers['X-CSRFToken'] = (await login.json()).csrf_token;
      }
      const cleanup = await page.request.delete(`${api}/api/user/account`,{headers:{...headers,'X-Confirm-Account-Deletion':'DELETE'}});
      expect(cleanup.status(),'Synthetic account and report cleanup').toBe(200);
    }
  }
});

test('real backend registration, cookies, privacy, scan receipt, history, and account deletion', async ({ page }) => {
  test.skip(!process.env.LIVE_API_BASE_URL, 'Set LIVE_API_BASE_URL to a disposable local backend.');
  const email = `browser-${crypto.randomUUID()}@example.com`;
  const password = `Browser-Test-${crypto.randomUUID()}!Aa9`;
  const storageAvailable = process.env.LIVE_REPORT_STORAGE !== 'false';
  const saveRequests = [];
  page.on('request', request => {
    if (request.method() === 'POST' && new URL(request.url()).pathname === '/api/reports') saveRequests.push(request.url());
  });
  await page.goto('/register');
  await page.getByLabel('Full name', { exact: true }).fill('Integration Explorer');
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByLabel('Confirm password').fill(password);
  await page.getByRole('button', { name: 'Create account', exact: true }).click();
  await expect(page).toHaveURL('/login');
  await expect(page.getByRole('button', { name: 'Log in', exact: true })).toBeEnabled();
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Log in', exact: true }).click();
  await expect(page).toHaveURL('/app');
  await page.getByRole('link', { name: 'Profile', exact: true }).first().click();
  await page.getByLabel('Full name', { exact: true }).fill('Updated Integration Explorer');
  await page.getByRole('button', { name: 'Save profile', exact: true }).click();
  await expect(page.locator('.profile-card h2')).toHaveText('Updated Integration Explorer');
  await page.getByRole('link', { name: 'Privacy center', exact: true }).first().click();
  const storage = page.getByRole('switch', { name: 'Allow optional report storage', exact: true });
  await expect(storage).toHaveAttribute('aria-checked', 'false');
  if (storageAvailable) {
    await storage.click();
    await expect(storage).toHaveAttribute('aria-checked', 'true');
  }
  await page.getByRole('link', { name: 'New scan', exact: true }).first().click();
  await page.getByLabel('Paste your message').fill('Your bank account will be blocked within 2 hours. Share your OTP 458921 immediately.');
  await page.getByRole('button', { name: 'Review & analyse message' }).click();
  await page.getByRole('checkbox').check();
  await page.getByRole('button', { name: 'Confirm & analyse' }).click();
  await expect(page.getByRole('heading', { name: 'Your security report.' })).toBeVisible();
  await expect(page.getByText('Rule-Based Analysis', { exact: true })).toBeVisible();
  await expect(page.locator('.risk-large strong')).toHaveText('High risk');
  await expect(page.locator('main')).not.toContainText('458921');
  const transientReport = page.url();
  await page.getByRole('link', { name: 'Overview', exact: true }).first().click();
  await expect(page.locator('.stat-total strong')).toHaveText('0');
  await expect(page.locator('.stat-unknown strong')).toHaveText('0');
  await page.goBack();
  await expect(page).toHaveURL(transientReport);
  await page.getByRole('button', { name: 'Save report with consent' }).click();
  if (storageAvailable) {
  await page.getByRole('checkbox').check();
  const savedResponse = page.waitForResponse(response => response.url().endsWith('/api/reports') && response.request().method() === 'POST');
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  const saved = await savedResponse;
  expect(saved.status(), await saved.text()).toBe(201);
  await expect(page.getByRole('button', { name: 'Saved', exact: true })).toBeDisabled();
  await expect(page.locator('main')).not.toContainText('Your bank account will be blocked within 2 hours.');
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Your security report.' })).toBeVisible();
  await expect(page.getByText('Rule-Based Analysis', { exact: true })).toBeVisible();
  await page.getByRole('link', { name: 'Overview', exact: true }).first().click();
  await expect(page.locator('.stat-total strong')).toHaveText('1');
  const stats = await page.request.get(`${process.env.LIVE_API_BASE_URL}/api/dashboard/stats`);
  expect((await stats.json()).total_saved_scans).toBe(1);
  } else {
    await expect(page.getByRole('dialog')).toHaveCount(0);
    await expect(page.getByRole('alert')).toBeVisible();
    expect(saveRequests).toHaveLength(0);
    const privacy = await page.request.get(`${process.env.LIVE_API_BASE_URL}/api/user/privacy`);
    expect(privacy.status()).toBe(200);
    expect((await privacy.json()).storage_available).toBe(false);
  }
  // Cloud opt-out still permits real backend rule analysis for all input types.
  await page.getByRole('link', { name: 'Privacy center', exact: true }).first().click();
  await page.getByRole('switch', { name: 'Allow cloud analysis', exact: true }).click();
  await page.getByRole('link', { name: 'URL scanner', exact: true }).first().click();
  await page.getByLabel('Suspicious URL', { exact: true }).fill('https://sbi.verify-bank.example/kyc?token=synthetic-private-token');
  await page.getByRole('button', { name: 'Review & analyse URL' }).click();
  await page.getByRole('checkbox').check();
  const localResult = page.waitForResponse(response=>response.url().endsWith('/api/scan/url') && response.request().method()==='POST');
  await page.getByRole('button', { name: 'Confirm & analyse' }).click();
  const localReport = await (await localResult).json();
  expect(localReport.ai_status).toBe('CONSENT_DENIED');
  expect(localReport.privacy.cloud_processing_used).toBe(false);
  expect(localReport.sanitized_text).not.toContain('synthetic-private-token');
  await expect(page.getByRole('heading', { name: 'Your security report.' })).toBeVisible();
  await page.getByRole('link', { name: 'Screenshot scanner', exact: true }).first().click();
  const image=await page.evaluate(()=>{const canvas=document.createElement('canvas');canvas.width=1000;canvas.height=150;const ctx=canvas.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,1000,150);ctx.fillStyle='black';ctx.font='40px Arial';ctx.fillText('Share your OTP immediately.',35,85);return canvas.toDataURL('image/png').split(',')[1];});
  await page.locator('input[type=file]').setInputFiles({name:'synthetic-ocr.png',mimeType:'image/png',buffer:Buffer.from(image,'base64')});
  await page.getByRole('button', { name: 'Extract text locally' }).click();
  await expect(page.getByLabel('Extracted text — review and correct')).toHaveValue(/Share your OTP/i,{timeout:30000});
  await page.getByRole('button', { name: 'Review & analyse extracted text' }).click();
  await page.getByRole('checkbox').check();
  await page.getByRole('button', { name: 'Confirm & analyse' }).click();
  await expect(page.getByRole('heading', { name: 'Your security report.' })).toBeVisible();
  await page.getByRole('link', { name: 'New scan', exact: true }).first().click();
  await page.getByRole('combobox', { name: 'Content language', exact: true }).selectOption('kn');
  await page.getByLabel('Paste your message').fill('ಈಗಲೇ ನಿಮ್ಮ ಒಟಿಪಿ ಕಳುಹಿಸಿ. ಖಾತೆ ನಿರ್ಬಂಧ ಆಗುತ್ತದೆ.');
  await page.getByRole('button', { name: 'Review & analyse message' }).click();
  await page.getByRole('checkbox').check();
  const kannadaResult=page.waitForResponse(response=>response.url().endsWith('/api/scan/text') && response.request().method()==='POST');
  await page.getByRole('button', { name: 'Confirm & analyse' }).click();
  const kannadaReport=await (await kannadaResult).json();
  expect(kannadaReport.language).toBe('kn');
  expect(kannadaReport.summary).toMatch(/[\u0c80-\u0cff]/);
  expect(kannadaReport.warning_signs.every(item=>kannadaReport.sanitized_text.includes(item.phrase))).toBe(true);
  await expect(page.getByRole('heading', { name: 'Your security report.' })).toBeVisible();
  if(storageAvailable) {
    await page.getByRole('link', { name: 'Privacy center', exact: true }).first().click();
    await page.getByRole('button', { name: 'Delete saved scan history', exact: true }).click();
    await page.getByRole('dialog').getByRole('button', { name: 'Delete', exact: true }).click();
    await page.getByRole('link', { name: 'Overview', exact: true }).first().click();
    await expect(page.locator('.stat-total strong')).toHaveText('0');
  }
  await page.getByRole('link', { name: 'Privacy center', exact: true }).first().click();
  await page.getByRole('button', { name: 'Delete account', exact: true }).click();
  await page.getByLabel('Type DELETE to confirm').fill('DELETE');
  await page.getByRole('button', { name: 'Delete', exact: true }).click();
  await expect(page).toHaveURL('/');
});
