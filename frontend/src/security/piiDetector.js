// Best-effort pattern matching, not a guarantee that every private detail is detected.
const patterns = [
  ['PASSWORD', /\b(?:password|passwd|pwd|ಪಾಸ್‌ವರ್ಡ್)\s*[:=\-]\s*[^\s,;]+/giu],
  ['EMAIL', /[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi],
  ['AADHAAR', /\b[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}\b/g],
  ['CARD', /\b(?:\d[ -]?){12,18}\d\b/g],
  ['OTP', /(?:\b(?:otp|one[ -]?time(?: password| code)?|verification code|security code|pin)\b|ಒಟಿಪಿ|ಓಟಿಪಿ)\s*(?:is|:|=|-|ಅಂದರೆ)?\s*\d{4,8}\b/giu],
  ['ACCOUNT', /\b(?:account(?:\s*(?:number|no\.?))?|a\/c)\s*[:=#\-]?\s*\d[\d -]{6,20}\d\b/gi],
  ['PHONE', /(?<!\w)(?:\+?91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?!\w)/g],
  ['PHONE', /(?<!\w)\+\d{1,3}[ .-]?(?:\(?\d{2,4}\)?[ .-]?){2,4}\d{2,4}(?!\w)/g],
  ['NUMBER', /\b\d{4,18}\b/g],
];

export function detectPII(text) {
  const matches = [];
  for (const [type, pattern] of patterns) {
    pattern.lastIndex = 0;
    for (const match of text.matchAll(pattern)) {
      const start = match.index;
      const end = start + match[0].length;
      if (!matches.some(item => start < item.end && end > item.start)) matches.push({ type, start, end });
    }
  }
  return matches.sort((a, b) => a.start - b.start);
}
