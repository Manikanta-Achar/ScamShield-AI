export async function extractImageText(file, language, onProgress, onWorker, onConfidence) {
  const { createWorker } = await import('tesseract.js');
  let worker, timer;
  let expired = false;
  const assets = new URL(`${import.meta.env.BASE_URL}ocr/`, window.location.origin).href;
  const operation = async () => {
    worker = await createWorker(language === 'kn' ? 'kan+eng' : 'eng', 1, {
      workerPath: `${assets}worker.min.js`, corePath: assets, langPath: assets,
      workerBlobURL: false,
      logger: event => { if (event.status === 'recognizing text' && !expired) onProgress(Math.round(event.progress * 100)); },
      errorHandler: () => {},
    });
    if (expired) { await worker.terminate(); throw new Error('OCR timed out'); }
    onWorker?.(worker);
    try {
      const { data } = await worker.recognize(file);
      onConfidence?.(Number.isFinite(data.confidence) ? data.confidence : null);
      return data.text;
    }
    finally { await worker.terminate(); onWorker?.(null); }
  };
  const timeout = new Promise((_,reject) => { timer = setTimeout(() => { expired = true; worker?.terminate(); onWorker?.(null); reject(new Error('OCR timed out')); },90000); });
  try { return await Promise.race([operation(),timeout]); }
  finally { clearTimeout(timer); }
}
