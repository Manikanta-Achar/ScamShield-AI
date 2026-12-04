export const SAMPLE_TYPES = ['bank', 'job', 'lottery', 'upi', 'safe'];
export const SAMPLE_KEYS = { bank: 'sampleBankText', job: 'demoJobText', lottery: 'demoLotteryText', upi: 'demoUPIText', safe: 'demoSafeText' };
export const SAMPLE_LABELS = { bank: 'sampleBank', job: 'sampleJob', lottery: 'sampleLottery', upi: 'sampleUPI', safe: 'sampleSafe' };
export const RISK_COLORS = { high: '#ef4444', medium: '#f59e0b', low: '#22c55e', unknown: '#94a3b8' };
export const DEMO_URL = 'https://secure-bank-verify.example/kyc';

export function exampleReport(sample, t, text, language, type, privacy) {
  const definitions = {
    bank: { risk: 'high', category: 'banking', summary: 'demoBankSummary', evidence: [['urgency', language === 'kn' ? '2 ಗಂಟೆಗಳಲ್ಲಿ' : '2 hours', 'urgencyExplanation'], ['impersonation', language === 'kn' ? 'ಬ್ಯಾಂಕ್ ಖಾತೆ' : 'bank account', 'impersonationExplanation'], ['otpRequest', 'OTP', 'otpExplanation']] },
    job: { risk: 'high', category: 'job', summary: 'demoJobSummary', evidence: [['paymentDemand', language === 'kn' ? 'ನೋಂದಣಿ ಶುಲ್ಕ' : 'registration fee', 'paymentExplanation']] },
    lottery: { risk: 'high', category: 'lottery', summary: 'demoLotterySummary', evidence: [['fakeReward', language === 'kn' ? '₹25 ಲಕ್ಷ' : '₹25 lakh', 'rewardExplanation'], ['paymentDemand', language === 'kn' ? 'ಸಂಸ್ಕರಣಾ ಶುಲ್ಕ' : 'processing payment', 'paymentExplanation']] },
    upi: { risk: 'high', category: 'upi', summary: 'demoUPISummary', evidence: [['upiWarning', 'UPI PIN', 'upiExplanation'], ['urgency', language === 'kn' ? 'ಈಗಲೇ' : 'Do it now', 'urgencyExplanation']] },
    safe: { risk: 'low', category: 'everyday', summary: 'demoSafeSummary', evidence: [] },
  };
  const item = definitions[sample];
  return {
    id: crypto.randomUUID(), risk: item.risk, riskScore: null, category: t(item.category),
    summary: t(item.summary), text, language, type, createdAt: new Date().toISOString(), privacy,
    evidence: item.evidence.map(([label, phrase, explanation]) => ({ label: t(label), phrase, explanation: t(explanation) })),
    urls: sample === 'bank' ? [{ domain: 'secure-bank-verify.example', status: 'unverified', indicators: [t('demoDomainNote')] }] : [],
    recommendations: [], demo: true, saved: false,
  };
}
