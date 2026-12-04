import { test, expect } from '@playwright/test';

// These are test-only HTTP fixtures. Runtime code contains no fake authentication.
test('authenticated scan transmits only masked text, honors cloud/storage consent, and saves by consent',async ({page}) => {
  let authenticated = false;
  const scanRequests=[], savedRequests=[];
  await page.route('**/api/**',async route => {
    const request=route.request(),path=new URL(request.url()).pathname;
    const send=(body,status=200)=>route.fulfill({status,json:body});
    if(path === '/api/auth/login') { authenticated=true; return send({ok:true}); }
    if(path === '/api/auth/me' || path === '/api/user/profile') return send(authenticated ? {id:'test-user',email:'test@example.com',name:'Test Explorer'}:{detail:'Unauthorized'},authenticated ? 200:401);
    if(path === '/api/reports' && request.method() === 'GET') return send({reports:[],total:0});
    if(path.startsWith('/api/scan/')) {
      const body=request.postDataJSON(); scanRequests.push({path,body});
      return send({id:`scan-${scanRequests.length}`,risk_level:'insufficient_evidence',summary:'No reliable classification was returned.',detected_language:'en',warning_signs:[],sanitized_text:body.text || body.url});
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
  await page.getByRole('checkbox').check();
  await page.getByRole('button',{name:'Save',exact:true}).click();
  await expect(page).toHaveURL('/app/reports/saved-report-1');
  expect(savedRequests).toHaveLength(1);
  expect(savedRequests[0].consent).toBe(true);
  expect(JSON.stringify(savedRequests)).not.toContain('ReintroducedSecret!');
  await page.getByRole('link',{name:'Privacy center',exact:true}).first().click();
  await page.getByRole('switch',{name:'Allow cloud analysis',exact:true}).click();
  await page.getByRole('link',{name:'New scan',exact:true}).first().click();
  await page.getByLabel('Paste your message').fill('Another message for analysis');
  await page.getByRole('button',{name:'Review & analyse message'}).click();
  await expect(page.getByRole('alert')).toContainText('Cloud analysis is disabled');
  expect(scanRequests).toHaveLength(1);
  const storage=await page.evaluate(()=>JSON.stringify(Object.fromEntries(Object.entries(localStorage))));
  expect(storage).not.toMatch(/test@example.com|TestOnlyPassword|top-secret|123456/);
});

test('screenshot scan sends JSON extracted text only; unavailable AI does not become a demo result',async ({page}) => {
  const bodies=[]; let fail=false;
  await page.route('**/api/**',async route=>{
    const request=route.request(),path=new URL(request.url()).pathname;
    if(path === '/api/auth/me') return route.fulfill({json:{id:'test-user',name:'Test',email:'test@example.com'}});
    if(path === '/api/reports') return route.fulfill({json:[]});
    if(path.startsWith('/api/scan/')) {
      bodies.push({path,body:request.postDataJSON(),type:request.headers()['content-type']});
      if(fail) return route.fulfill({status:503,json:{detail:'AI unavailable'}});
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
  await expect(page.getByRole('alert')).toContainText('The service is unavailable');
  await expect(page.getByRole('heading',{name:'Your security report.'})).toHaveCount(0);
  await expect(page.locator('.demo-banner')).toHaveCount(0);
});
