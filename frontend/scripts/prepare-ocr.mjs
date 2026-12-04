import { mkdir, copyFile, writeFile, readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const output = path.join(root, 'public', 'ocr');
await mkdir(output, { recursive: true });
const packageDir = name => path.dirname(require.resolve(`${name}/package.json`));
async function copyIfChanged(source, target) {
  try { if ((await readFile(source)).equals(await readFile(target))) return; } catch { /* First preparation. */ }
  await copyFile(source,target);
}
const workerDir = packageDir('tesseract.js');
const coreDir = packageDir('tesseract.js-core');
await copyIfChanged(path.join(workerDir,'dist','worker.min.js'),path.join(output,'worker.min.js'));
for (const filename of ['tesseract-core-lstm.wasm.js','tesseract-core-simd-lstm.wasm.js']) {
  await copyIfChanged(path.join(coreDir,filename),path.join(output,filename));
}
for (const language of ['eng','kan']) {
  await copyIfChanged(path.join(packageDir(`@tesseract.js-data/${language}`),'4.0.0_best_int',`${language}.traineddata.gz`),path.join(output,`${language}.traineddata.gz`));
}
await copyIfChanged(path.join(coreDir,'LICENSE'),path.join(output,'LICENSE.txt'));
const notice = 'OCR assets: Tesseract.js and Tesseract.js-core (Apache-2.0), https://github.com/naptha/tesseract.js and https://github.com/naptha/tesseract.js-core. Language data package metadata: @tesseract.js-data/eng and @tesseract.js-data/kan (MIT), https://github.com/naptha/tessdata. Original Tesseract language training data is Apache-2.0, https://github.com/tesseract-ocr/tessdata. See LICENSE.txt.\n';
let previousNotice = '';
try { previousNotice = await readFile(path.join(output,'NOTICE.txt'),'utf8'); } catch { /* First preparation. */ }
if (notice !== previousNotice) await writeFile(path.join(output,'NOTICE.txt'),notice);
console.log('Local English and Kannada OCR assets are ready.');
