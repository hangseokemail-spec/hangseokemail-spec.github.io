// 버전 표시 점검·올리기
//   node tests/version.mjs              → js/version.js와 version.json이 같은지 확인
//   node tests/version.mjs --bump "메모" → 오늘 날짜로 다음 번호를 붙여 두 파일을 함께 바꿈(예 2026.11.23-2)
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const jsPath = join(root, 'js/version.js'), jsonPath = join(root, 'version.json');
const js = readFileSync(jsPath, 'utf8');
const pick = (k) => js.match(new RegExp(`${k} = '([^']*)'`))?.[1];
const cur = { v: pick('APP_VERSION'), built: pick('APP_BUILT'), note: pick('APP_NOTE') };
const json = JSON.parse(readFileSync(jsonPath, 'utf8'));

const i = process.argv.indexOf('--bump');
if (i >= 0) {
  const note = (process.argv[i + 1] || '').replace(/'/g, '’');
  const now = new Date(Date.now() + 9 * 3600e3); // 한국 시간
  const day = now.toISOString().slice(0, 10).replace(/-/g, '.');
  const n = cur.v?.startsWith(day) ? +cur.v.split('-')[1] + 1 : 1;
  const v = `${day}-${n}`, built = now.toISOString().slice(0, 16).replace('T', ' ');
  writeFileSync(jsPath, js.replace(/APP_VERSION = '[^']*'/, `APP_VERSION = '${v}'`).replace(/APP_BUILT = '[^']*'/, `APP_BUILT = '${built}'`).replace(/APP_NOTE = '[^']*'/, `APP_NOTE = '${note}'`));
  writeFileSync(jsonPath, JSON.stringify({ v, built, note }) + '\n');
  console.log(`버전 ${v} (${built}) ${note}`);
} else {
  const ok = cur.v && cur.v === json.v && cur.built === json.built && cur.note === json.note;
  console.log(ok ? `version: 통과 1 / 실패 0 (${cur.v})` : `version: 통과 0 / 실패 1 — js/version.js(${cur.v})와 version.json(${json.v})이 달라요. --bump로 함께 바꾸세요.`);
  if (!ok) process.exit(1);
}
