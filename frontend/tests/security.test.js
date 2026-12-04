import { test } from 'node:test';
import assert from 'node:assert/strict';
import { maskSensitiveData } from '../src/security/dataMasking.js';
import { parseSafeURL, validImage, passwordStrength, validText } from '../src/security/inputValidator.js';
import en from '../src/locales/en.json' with { type: 'json' };
import kn from '../src/locales/kn.json' with { type: 'json' };

test('masks identifiable credentials and common Indian sensitive patterns', () => {
  const original = 'OTP: 123456; password: Hunter!abc; email me user@example.com; phone +91 9876543210; Aadhaar 2345 6789 0123; account number 112233445566; card 4111 1111 1111 1111';
  const masked = maskSensitiveData(original);
  for (const secret of ['123456','Hunter!abc','user@example.com','9876543210','2345 6789 0123','112233445566','4111 1111 1111 1111']) assert.equal(masked.text.includes(secret),false,secret);
  assert.ok(masked.count >= 7);
});
test('masks all URL query values, fragments, and embedded credentials', () => {
  const masked = maskSensitiveData('See https://alice:secret@example.com/path?code=private&next=hidden#access-token');
  for (const secret of ['alice','secret','private','hidden','access-token']) assert.equal(masked.text.includes(secret),false);
  assert.ok(masked.text.includes('example.com/path'));
  assert.ok(masked.count >= 4);
});
test('masking is idempotent and catches private data reintroduced by editing', () => {
  const first = maskSensitiveData('Send OTP 123456 to user@example.com https://example.com/?session=token');
  assert.equal(maskSensitiveData(first.text).text,first.text);
  assert.equal(maskSensitiveData(`${first.text} phone 9876543210`).text.includes('9876543210'),false);
});
test('preserves warning context and renders hostile markup as a string', () => {
  const input = '<img src=x onerror=alert(1)> Your bank account will be blocked in 2 hours. Share your OTP.';
  assert.equal(maskSensitiveData(input).text,input);
});
test('rejects unsafe URL protocols, credentials and malformed URLs', () => {
  for (const url of ['javascript:alert(1)','file:///secret','data:text/html,a','https://name:pass@example.com','not a URL','https://localhost']) assert.equal(parseSafeURL(url),null);
  assert.equal(parseSafeURL('https://bank.example/a?otp=123456').hostname,'bank.example');
});
test('validates file limits, text limits and password strength', () => {
  assert.equal(validImage({type:'image/png',size:100}),true);
  assert.equal(validImage({type:'image/svg+xml',size:100}),false);
  assert.equal(validImage({type:'image/png',size:11*1024*1024}),false);
  assert.equal(validText('a'.repeat(10001)),false);
  assert.equal(validText('Hello suspicious message'),true);
  assert.equal(passwordStrength('LongSecret42!'),5);
  assert.ok(passwordStrength('password') < 5);
});
test('English and Kannada translations have matching keys and interpolation tokens', () => {
  assert.deepEqual(Object.keys(en).sort(),Object.keys(kn).sort());
  for (const key of Object.keys(en)) {
    assert.ok(kn[key].length > 0,key);
    assert.deepEqual(en[key].match(/\{\{\w+\}\}/g),kn[key].match(/\{\{\w+\}\}/g),key);
  }
});
