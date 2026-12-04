import api from './api';
import { maskSensitiveData } from '../security/dataMasking';

export const scanService = {
  async analyse({ type, text, language, signal }) {
    if (!['text', 'url', 'screenshot'].includes(type)) throw new Error('Invalid scan type');
    // Defense in depth: the network boundary repeats local masking, including edited text.
    const sanitized = maskSensitiveData(text).text;
    const payload = type === 'url' ? { url: sanitized, language, consent: true } : { text: sanitized, language, consent: true };
    const response = await api.post(`/api/scan/${type}`, payload, { signal });
    return response.data;
  },
};
