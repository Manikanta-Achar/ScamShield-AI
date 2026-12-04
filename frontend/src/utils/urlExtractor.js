export const extractURLs = text => [...new Set(String(text).match(/https?:\/\/[^\s<>"']+/gi) || [])];
