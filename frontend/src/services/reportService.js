import api from './api';
import { maskSensitiveData } from '../security/dataMasking';

export function normalizeReport(data, input = {}) {
  const source = data?.report || data || {};
  const rawRisk = String(source.risk_level || source.risk || 'unknown').toLowerCase().replace(/[_ -]?risk$/, '');
  const evidence = Array.isArray(source.warning_signs) ? source.warning_signs : Array.isArray(source.evidence) ? source.evidence : [];
  return {
    id: String(source.id || source.scan_id || crypto.randomUUID()),
    saveToken: typeof source.save_token === 'string' ? source.save_token : null,
    analysisMode: typeof source.analysis_mode === 'string' ? source.analysis_mode : '',
    aiStatus: typeof source.ai_status === 'string' ? source.ai_status : '',
    uncertainty: Array.isArray(source.uncertainty_warnings) ? source.uncertainty_warnings.filter(item => typeof item === 'string') : [],
    risk: ['high', 'medium', 'low'].includes(rawRisk) ? rawRisk : 'unknown',
    riskScore: typeof source.risk_score === 'number' && Number.isFinite(source.risk_score) ? source.risk_score : null,
    category: typeof source.category === 'string' ? source.category : '',
    language: typeof source.language === 'string' ? source.language : typeof source.detected_language === 'string' ? source.detected_language : '',
    detectedLanguage: typeof source.detected_language === 'string' ? source.detected_language : source.language || '',
    summary: typeof source.summary === 'string' ? source.summary : typeof source.explanation === 'string' ? source.explanation : '',
    text: source.sanitized_text ?? input.text ?? '',
    type: input.type || source.type || 'text',
    evidence: evidence.map(e => typeof e === 'string' ? { label: e, explanation: e, phrase: '', source: 'RULE_BASED' } : { label: String(e.label || e.type || ''), explanation: String(e.explanation || ''), phrase: String(e.phrase || ''), source: e.source === 'AI' ? 'AI' : 'RULE_BASED' }),
    urls: (Array.isArray(source.url_analysis) ? source.url_analysis : source.url_analysis && typeof source.url_analysis === 'object' ? [source.url_analysis] : []).map(u => ({ domain: String(u.domain || ''), status: String(u.reputation_status || u.status || 'unverified'), indicators: Array.isArray(u.indicators) ? u.indicators.map(String) : [] })),
    recommendations: Array.isArray(source.recommendations) ? source.recommendations.filter(r => typeof r === 'string') : [],
    createdAt: source.created_at || new Date().toISOString(),
    privacy: source.privacy || input.privacy ? { ...input.privacy, ...source.privacy } : null,
    saved: Boolean(input.saved),
    demo: false,
  };
}

export const reportService = {
  async list() {
    // Collect all pages; the server must scope every page to the cookie session.
    const all = [];
    let page = 1;
    while (page <= 1000) {
      const { data } = await api.get('/api/reports', { params: { page, page_size: 100 } });
      const items = Array.isArray(data) ? data : data.reports || data.items || [];
      if (!Array.isArray(items)) throw new Error('Invalid report list');
      all.push(...items.map(item => normalizeReport(item, { saved: true })));
      if (Array.isArray(data) || (!data.has_more && !(Number(data.total) > all.length))) return all;
      if (!items.length) throw new Error('Incomplete report pagination');
      page++;
    }
    throw new Error('Report pagination limit');
  },
  get: id => api.get(`/api/reports/${encodeURIComponent(id)}`).then(r => normalizeReport(r.data, { saved: true })),
  save: report => api.post('/api/reports', {
    scan_id: report.id, save_token: report.saveToken, sanitized_text: maskSensitiveData(report.text).text, risk_level: report.risk,
    category: report.category, summary: report.summary, warning_signs: report.evidence,
    ...(report.riskScore !== null ? { risk_score: report.riskScore } : {}),
    url_analysis: report.urls.map(url => ({ domain: url.domain, reputation_status: url.status, indicators: url.indicators })),
    created_at: report.createdAt,
    recommendations: report.recommendations, language: report.language, type: report.type,
    privacy: report.privacy, consent: true,
  }).then(r => r.data),
  delete: id => api.delete(`/api/reports/${encodeURIComponent(id)}`),
  clear: () => api.delete('/api/reports'),
};
