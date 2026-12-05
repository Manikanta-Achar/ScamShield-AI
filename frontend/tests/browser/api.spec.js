import { test, expect } from '@playwright/test';

test('registration identifies a rejected website origin instead of reporting a connection outage', async ({ page }) => {
  let registrations = 0;
  await page.route('**/api/**', async route => {
    const request = route.request(), path = new URL(request.url()).pathname;
    if (path === '/api/auth/csrf') return route.fulfill({ status: 200, json: { csrf_token: 'test-only-csrf-token' } });
    if (path === '/api/auth/register') {
      registrations += 1;
      expect(request.method()).toBe('POST');
      expect(request.postDataJSON().password).toBe('River!Cedar4827');
      return route.fulfill({ status: 403, json: { detail: 'Origin is not allowed' } });
    }
    return route.fulfill({ status: 401, json: { detail: 'Unauthorized' } });
  });
  await page.goto('/register');
  await page.getByLabel('Full name').fill('Synthetic Tester');
  await page.getByLabel('Email address').fill('synthetic@example.com');
  await page.getByLabel('Password', { exact: true }).fill('River!Cedar4827');
  await page.getByLabel('Confirm password').fill('River!Cedar4827');
  await page.getByRole('button', { name: 'Create account', exact: true }).click();
  await expect(page.getByRole('alert')).toHaveText('Account access is not configured for this website. Please contact the site owner.');
  expect(registrations).toBe(1);
  await expect(page).toHaveURL('/register');
});

// These are test-only HTTP fixtures. Runtime code contains no fake authentication.
test('authenticated scan transmits only masked text, honors cloud/storage consent, and saves by consent',async ({page}) => {
  let authenticated = false, storageEnabled = false;
  const scanRequests=[], savedRequests=[], privacyUpdates=[];
  await page.route('**/api/**',async route => {
    const request=route.request(),path=new URL(request.url()).pathname;
    const send=(body,status=200)=>route.fulfill({status,json:body});
    if(path === '/api/auth/csrf') return send({csrf_token:'test-only-csrf-token'});
    if(path === '/api/auth/refresh') return send({detail:'Unauthorized'},401);
    if(path === '/api/auth/login') { authenticated=true; return send({ok:true}); }
    if(path === '/api/auth/me' || path === '/api/user/profile') return send(authenticated ? {id:'test-user',email:'test@example.com',name:'Test Explorer',report_storage_enabled:storageEnabled}:{detail:'Unauthorized'},authenticated ? 200:401);
    if(path === '/api/user/privacy') {
      if(request.method() === 'PATCH') { privacyUpdates.push(request.postDataJSON()); storageEnabled=request.postDataJSON().report_storage_enabled; }
      return send({report_storage_enabled:storageEnabled,storage_available:true});
    }
    if(path === '/api/reports' && request.method() === 'GET') return send({reports:[],total:0});
    if(path.startsWith('/api/scan/')) {
      const body=request.postDataJSON(); scanRequests.push({path,body});
      return send({id:`scan-${scanRequests.length}`,save_token:'test-only-receipt',risk_level:'insufficient_evidence',summary:'No reliable classification was returned.',detected_language:'en',warning_signs:[],sanitized_text:body.text || body.url,
        analysis_mode:'RULE_BASED',ai_status:body.consent ? 'DISABLED':'CONSENT_DENIED',privacy:{cloud_processing_used:false,masking_pass_performed:true}});
    }
    if(path === '/api/reports' && request.method() === 'POST') { savedRequests.push(request.postDataJSON()); return send({id:'saved-report-1'}); }
    if(path === '/api/auth/logout') { authenticated=false; return send({ok:true}); }
    return send({detail:'Not found'},404);
  });
  await page.goto('/login');
  await page.getByLabel('Email address').fill('test@example.com');
  await page.getByLabel('Password',{exact:true}).fill('TestOnlyPassword42!');
  await page.getByRole('button',{name:'Log in',exact:true}).click();
  await expect(page).toHaveURL('/app');
  await expect(page.locator('.demo-banner')).toHaveCount(0);
  await page.getByRole('link',{name:'New scan',exact:true}).first().click();
  const original='OTP 123456. Contact private@example.com or +91 9876543210. Visit https://example.com/?token=top-secret#private-fragment';
  await page.getByLabel('Paste your message').fill(original);
  await page.getByRole('button',{name:'Review & analyse message'}).click();
  expect(scanRequests).toHaveLength(0);
  await page.getByLabel('Sanitized text · editable').fill(`${await page.getByLabel('Sanitized text · editable').inputValue()} password: ReintroducedSecret!`);
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Confirm & analyse'}).click();
  await expect(page.getByRole('heading',{name:'Your security report.'})).toBeVisible();
  expect(scanRequests).toHaveLength(1);
  const payload=JSON.stringify(scanRequests[0].body);
  for(const secret of ['123456','private@example.com','9876543210','top-secret','private-fragment','ReintroducedSecret!']) expect(payload).not.toContain(secret);
  expect(Object.keys(scanRequests[0].body).sort()).toEqual(['consent','language','text']);
  await expect(page.locator('.risk-large strong')).toHaveText('Unknown');
  await expect(page.getByText('Backend risk score')).toHaveCount(0);
  expect(savedRequests).toHaveLength(0);
  await page.getByRole('button',{name:'Save report with consent'}).click();
  await expect(page.getByRole('dialog')).toContainText('Enable optional report storage for your account');
  await expect(page.getByRole('button',{name:'Save',exact:true})).toBeDisabled();
  await page.getByRole('button',{name:'Cancel',exact:true}).click();
  expect(privacyUpdates).toHaveLength(0);
  expect(savedRequests).toHaveLength(0);
  await page.getByRole('button',{name:'Save report with consent'}).click();
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Save',exact:true}).click();
  await expect(page).toHaveURL('/app/reports/saved-report-1');
  expect(savedRequests).toHaveLength(1);
  expect(savedRequests[0].consent).toBe(true);
  expect(privacyUpdates).toEqual([{report_storage_enabled:true}]);
  expect(JSON.stringify(savedRequests)).not.toContain('ReintroducedSecret!');
  await page.getByRole('link',{name:'Privacy center',exact:true}).first().click();
  await expect(page.getByRole('switch',{name:'Allow optional report storage',exact:true})).toHaveAttribute('aria-checked','true');
  await page.getByRole('switch',{name:'Allow cloud analysis',exact:true}).click();
  await page.getByRole('link',{name:'New scan',exact:true}).first().click();
  await page.getByLabel('Paste your message').fill('Another message for analysis');
  await page.getByRole('button',{name:'Review & analyse message'}).click();
  await expect(page.getByRole('dialog')).toContainText('local rule analysis');
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Confirm & analyse'}).click();
  await expect(page.getByRole('heading',{name:'Your security report.'})).toBeVisible();
  expect(scanRequests).toHaveLength(2);
  expect(scanRequests[1].body.consent).toBe(false);
  await expect(page.locator('.report-meta')).toContainText('Rule-Based Analysis');
  const storage=await page.evaluate(()=>JSON.stringify(Object.fromEntries(Object.entries(localStorage))));
  expect(storage).not.toMatch(/test@example.com|TestOnlyPassword|top-secret|123456/);
});

for (const scenario of ['operator-disabled', 'operator-disabled-no-receipt', 'missing-receipt']) {
test(`saving explains ${scenario} without silently changing consent or storing a report`,async ({page})=>{
  let privacyUpdates=0, reportSaves=0;
  await page.route('**/api/**',async route=>{
    const request=route.request(),path=new URL(request.url()).pathname;
    const send=(json,status=200)=>route.fulfill({status,json});
    if(path==='/api/auth/csrf') return send({csrf_token:'test-only-csrf'});
    if(path==='/api/auth/me') return send({id:'storage-fixture-user',name:'Storage Explorer',email:'storage@example.com',report_storage_enabled:false});
    if(path==='/api/user/privacy') {
      if(request.method()==='PATCH') { privacyUpdates++; return send({detail:'Report storage is disabled by the operator'},403); }
      return send({storage_available:scenario==='missing-receipt',report_storage_enabled:false});
    }
    if(path==='/api/reports') {
      if(request.method()==='POST') reportSaves++;
      return send({reports:[],total:0});
    }
    if(path==='/api/scan/text') return send({id:'unsaved-storage-fixture',save_token:scenario==='operator-disabled'?'test-only-receipt':null,risk_level:'UNKNOWN',sanitized_text:request.postDataJSON().text});
    return send({},404);
  });
  await page.goto('/app/scan');
  await page.getByLabel('Paste your message').fill('A synthetic message for a storage check.');
  await page.getByRole('button',{name:'Review & analyse message'}).click();
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Confirm & analyse'}).click();
  await expect(page.getByRole('heading',{name:'Your security report.'})).toBeVisible();
  await page.getByRole('button',{name:'Save report with consent'}).click();
  if(scenario.startsWith('operator-disabled')) {
    if(scenario==='operator-disabled') {
      expect(privacyUpdates).toBe(0);
      await page.getByRole('checkbox').check();
      await page.getByRole('button',{name:'Save',exact:true}).click();
    }
    await expect(page.getByRole('alert')).toContainText('Report saving is disabled on this server');
    expect(privacyUpdates).toBe(scenario==='operator-disabled'?1:0);
    await page.getByRole('link',{name:'Privacy center',exact:true}).first().click();
    await expect(page.getByRole('switch',{name:'Allow optional report storage',exact:true})).toBeDisabled();
  } else {
    await expect(page.getByRole('dialog')).toHaveCount(0);
    await expect(page.getByRole('alert')).toContainText('Run a new scan');
    expect(privacyUpdates).toBe(0);
    await page.getByRole('alert').getByRole('link',{name:'New scan',exact:true}).click();
    await expect(page.getByLabel('Paste your message')).toBeVisible();
  }
  expect(reportSaves).toBe(0);
});
}

test('profile updates persist and dashboard counts only canonical saved reports',async ({page})=>{
  let profile={id:'profile-user',name:'Original Explorer',email:'profile@example.com',preferred_language:'en',report_storage_enabled:true};
  let saved=[], bulkClears=0, profileUpdates=0;
  await page.route('**/api/**',async route=>{
    const request=route.request(),path=new URL(request.url()).pathname;
    const send=(json,status=200)=>route.fulfill({status,json});
    if(path==='/api/auth/csrf') return send({csrf_token:'test-only-csrf'});
    if(path==='/api/user/privacy') return send({report_storage_enabled:true,storage_available:true});
    if(path==='/api/auth/me' || path==='/api/user/profile') {
      if(request.method()==='PATCH') { profileUpdates++; profile={...profile,...request.postDataJSON()}; }
      return send({user:profile});
    }
    if(path==='/api/reports' && request.method()==='GET') return send({reports:saved,total:saved.length});
    if(path==='/api/reports' && request.method()==='DELETE') { bulkClears++; saved=[]; return send({deleted:1}); }
    if(path==='/api/reports' && request.method()==='POST') {
      const body=request.postDataJSON();
      const stored={...body,id:body.scan_id,sanitized_text:'',warning_signs:body.warning_signs.map(item=>({...item,phrase:''})),
        analysis_mode:'RULE_BASED',privacy:{report_saved:true,content_retained:false,raw_data_stored:false,cloud_processing_used:false}};
      saved=[stored];return send(stored,201);
    }
    if(path==='/api/scan/text') return send({id:'saved-boundary-fixture',save_token:'test-only-receipt',language:'en',type:'text',
      created_at:new Date().toISOString(),risk_level:'HIGH',risk_score:80,category:'Banking Phishing',analysis_mode:'RULE_BASED',
      summary:'A test-only fixture. <img src=x onerror="window.scamshieldXss=true">',sanitized_text:request.postDataJSON().text,
      warning_signs:[{label:'OTP request',phrase:'Share your OTP',explanation:'Requests an authorization code.',source:'RULE_BASED'}],recommendations:['Verify independently.']});
    return send({},404);
  });
  await page.goto('/app/profile');
  await page.getByLabel('Full name',{exact:true}).fill('Updated Explorer');
  await page.getByRole('button',{name:'Save profile',exact:true}).click();
  await expect(page.locator('.profile-card h2')).toHaveText('Updated Explorer');
  expect(profileUpdates).toBe(1);
  await page.reload();
  await expect(page.locator('.profile-card h2')).toHaveText('Updated Explorer');
  await page.getByRole('link',{name:'New scan',exact:true}).first().click();
  await page.getByLabel('Paste your message').fill('Share your OTP immediately to restore access.');
  await page.getByRole('button',{name:'Review & analyse message'}).click();
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Confirm & analyse'}).click();
  await expect(page.getByRole('heading',{name:'Your security report.'})).toBeVisible();
  const reportURL=page.url();
  await expect(page.locator('img[src="x"]')).toHaveCount(0);
  expect(await page.evaluate(()=>Boolean(window.scamshieldXss))).toBe(false);
  await page.getByRole('link',{name:'Overview',exact:true}).first().click();
  await expect(page.locator('.stat-total strong')).toHaveText('0');
  await expect(page.locator('.stat-unknown strong')).toHaveText('0');
  await expect(page.locator('.unsaved-scans')).toContainText('Report not saved');
  await expect(page.locator('.unsaved-scans')).toContainText('cleared on refresh');
  await page.locator('.unsaved-scans').getByRole('link',{name:/Banking Phishing/}).click();
  await expect(page).toHaveURL(reportURL);
  await page.getByRole('button',{name:'Save report with consent'}).click();
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Save',exact:true}).click();
  await expect(page.getByRole('button',{name:'Saved',exact:true})).toBeDisabled();
  await expect(page.locator('main')).not.toContainText('Share your OTP immediately to restore access.');
  await page.getByRole('link',{name:'Overview',exact:true}).first().click();
  await expect(page.locator('.stat-total strong')).toHaveText('1');
  await expect(page.locator('.stat-high strong')).toHaveText('1');
  await expect(page.locator('.unsaved-scans')).toHaveCount(0);
  await page.getByRole('link',{name:'Privacy center',exact:true}).first().click();
  await page.getByRole('button',{name:'Delete saved scan history',exact:true}).click();
  await page.getByRole('dialog').getByRole('button',{name:'Delete',exact:true}).click();
  await expect(page.getByRole('dialog')).toHaveCount(0);
  expect(bulkClears).toBe(1);
  await page.getByRole('link',{name:'Overview',exact:true}).first().click();
  await expect(page.locator('.stat-total strong')).toHaveText('0');
});

test('screenshot scan sends JSON extracted text only; unavailable AI does not become a demo result',async ({page}) => {
  const bodies=[]; let fail=false;
  await page.route('**/api/**',async route=>{
    const request=route.request(),path=new URL(request.url()).pathname;
    if(path === '/api/auth/csrf') return route.fulfill({json:{csrf_token:'test-only-csrf-token'}});
    if(path === '/api/auth/me') return route.fulfill({json:{id:'test-user',name:'Test',email:'test@example.com'}});
    if(path === '/api/reports') return route.fulfill({json:[]});
    if(path.startsWith('/api/scan/')) {
      bodies.push({path,body:request.postDataJSON(),type:request.headers()['content-type']});
      if(fail) return route.fulfill({status:503,headers:{'X-Analysis-Status':'UNAVAILABLE'},json:{detail:'AI unavailable'}});
      return route.fulfill({json:{id:'screenshot-report',risk_level:'medium',summary:'Test evidence from sanitized text.'}});
    }
    return route.fulfill({status:404,json:{}});
  });
  await page.goto('/app/scan/screenshot');
  await page.getByLabel('Extracted text — review and correct').fill('OTP 345678 is private. A suspicious request asks for it.');
  await page.getByRole('button',{name:'Review & analyse extracted text'}).click();
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Confirm & analyse'}).click();
  await expect(page.getByRole('heading',{name:'Your security report.'})).toBeVisible();
  expect(bodies[0].path).toBe('/api/scan/screenshot');
  expect(bodies[0].type).toContain('application/json');
  expect(Object.keys(bodies[0].body).sort()).toEqual(['consent','language','text']);
  expect(JSON.stringify(bodies[0].body)).not.toContain('345678');
  fail=true;
  await page.getByRole('link',{name:'New scan',exact:true}).first().click();
  await page.getByLabel('Paste your message').fill('This request should fail visibly without a fake result.');
  await page.getByRole('button',{name:'Review & analyse message'}).click();
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Confirm & analyse'}).click();
  await expect(page.getByRole('alert')).toContainText('AI Service Unavailable');
  await expect(page.getByRole('heading',{name:'Your security report.'})).toHaveCount(0);
  await expect(page.locator('.demo-banner')).toHaveCount(0);
});

test('local OCR confidence and AI report metadata survive the frontend save boundary',async ({page}) => {
  test.setTimeout(120000);
  let scanPayload, savedPayload;
  await page.route('**/api/**',async route=>{
    const request=route.request(),path=new URL(request.url()).pathname;
    const send=(json,status=200)=>route.fulfill({status,json});
    if(path === '/api/auth/csrf') return send({csrf_token:'test-only-csrf-token'});
    if(path === '/api/auth/me') return send({id:'test-user',email:'test@example.com',name:'Test',report_storage_enabled:true});
    if(path === '/api/reports' && request.method() === 'GET') return send({reports:[],total:0});
    if(path === '/api/reports' && request.method() === 'POST') { savedPayload=request.postDataJSON(); return send({id:'saved-ai-fixture'}); }
    if(path === '/api/scan/screenshot') {
      scanPayload=request.postDataJSON();
      return send({id:'ai-fixture',save_token:'test-only-signed-receipt',type:'screenshot',language:'en',detected_language:'en',
        analysis_mode:'AI',ai_status:'COMPLETED',risk_level:'MEDIUM',risk_score:25,category:'General Review',
        summary:'Test-only structured response from an intercepted API fixture.',sanitized_text:scanPayload.text,
        warning_signs:[{label:'Contextual persuasion',phrase:scanPayload.text.slice(0,20),explanation:'Test-only explanation.',source:'AI'}],
        uncertainty_warnings:['The sender identity remains unverified.'],recommendations:['Verify independently.'],
        created_at:'2026-12-05T00:00:00Z',privacy:{masking_pass_performed:true,raw_data_stored:false,cloud_processing_used:true}});
    }
    return send({},404);
  });
  await page.goto('/app/scan/screenshot');
  const image=await page.evaluate(()=>{
    const canvas=document.createElement('canvas');canvas.width=1200;canvas.height=150;
    const ctx=canvas.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,1200,150);ctx.fillStyle='black';ctx.font='38px Arial';
    ctx.fillText('Keep this request secret from your family.',30,85);return canvas.toDataURL('image/png').split(',')[1];
  });
  await page.locator('input[type=file]').setInputFiles({name:'synthetic.png',mimeType:'image/png',buffer:Buffer.from(image,'base64')});
  await page.getByRole('button',{name:'Extract text locally'}).click();
  await expect(page.getByLabel('Extracted text — review and correct')).toHaveValue(/Keep this request secret/i,{timeout:100000});
  await page.getByRole('button',{name:'Review & analyse extracted text'}).click();
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Confirm & analyse'}).click();
  await expect(page.locator('.report-meta')).toContainText('AI-Powered Analysis');
  await expect(page.getByText('The sender identity remains unverified.',{exact:true})).toBeVisible();
  expect(Object.keys(scanPayload).sort()).toEqual(['consent','language','ocr_confidence','text']);
  expect(Number.isFinite(scanPayload.ocr_confidence)).toBe(true);
  expect(scanPayload.ocr_confidence).toBeGreaterThanOrEqual(0);
  expect(scanPayload.ocr_confidence).toBeLessThanOrEqual(100);
  expect(JSON.stringify(scanPayload)).not.toContain(image);
  await page.getByRole('button',{name:'Save report with consent'}).click();
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Save',exact:true}).click();
  await expect(page).toHaveURL('/app/reports/saved-ai-fixture');
  expect(savedPayload.warning_signs[0].source).toBe('AI');
  expect(savedPayload.save_token).toBe('test-only-signed-receipt');
});
