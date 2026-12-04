import { detectPII } from './piiDetector.js';
import { sanitizeURL } from './urlSanitizer.js';

export function maskSensitiveData(input = '') {
  let urlCount = 0;
  const withSafeURLs = String(input).replace(/https?:\/\/[^\s<>"']+/gi, value => {
    const result = sanitizeURL(value);
    urlCount += result.sensitive.length;
    return result.text;
  });
  const fields = detectPII(withSafeURLs);
  let text = withSafeURLs;
  for (const field of [...fields].reverse()) {
    text = text.slice(0, field.start) + `[${field.type}_MASKED]` + text.slice(field.end);
  }
  return { text, count: fields.length + urlCount, fields };
}
