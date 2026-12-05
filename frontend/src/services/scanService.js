import api from './api';
import { maskSensitiveData } from '../security/dataMasking';

export const scanService = {
  async analyse({ type, text, language, signal, ocrConfidence, cloudConsent = true }) {
    if (!['text', 'url', 'screenshot'].includes(type)) throw new Error('Invalid scan type');
    // Defense in depth: the network boundary repeats local masking, including edited text.
    const sanitized = maskSensitiveData(text).text;
    const payload = type === 'url' ? { url: sanitized, language, consent: cloudConsent === true } : { text: sanitized, language, consent: cloudConsent === true };
    if (type === 'screenshot' && Number.isFinite(ocrConfidence) && ocrConfidence >= 0 && ocrConfidence <= 100) payload.ocr_confidence = ocrConfidence;
    const response = await api.post(`/api/scan/${type}`, payload, { signal });
    return response.data;
  },
};
