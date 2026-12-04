export function sanitizeURL(value) {
  try {
    const url = new URL(value);
    if (!['http:', 'https:'].includes(url.protocol)) return { text: value, sensitive: [] };
    const sensitive = [];
    if (url.username || url.password) { url.username = ''; url.password = ''; sensitive.push('CREDENTIALS'); }
    // Query values and fragments can contain arbitrary secrets, even with innocuous names.
    for (const key of new Set(url.searchParams.keys())) {
      const values = url.searchParams.getAll(key);
      if (values.some(v => v !== '[MASKED]')) sensitive.push('URL_PARAMETER');
      url.searchParams.delete(key);
      url.searchParams.append(key, '[MASKED]');
    }
    if (url.hash && url.hash !== '#[MASKED]') { url.hash = '[MASKED]'; sensitive.push('URL_FRAGMENT'); }
    return { text: url.toString(), sensitive };
  } catch { return { text: value, sensitive: [] }; }
}
