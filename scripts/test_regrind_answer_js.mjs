// 진행 조회 화면 붙여넣기 찾기(JS findOrders) 시험 — scripts/regrind_answer.py find() 와 같은 결과인지(2026-12-16)
// 사용: node scripts/test_regrind_answer_js.mjs   (같은 시험 자료: scripts/regrind_answer_cases.json)
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const src = fs.readFileSync(path.join(ROOT, 'erp', 'as_tracker_html.py'), 'utf8');
const code = src.slice(src.indexOf('// <find>'), src.indexOf('// </find>'));
const findOrders = new Function(code + '; return findOrders;')();
const C = JSON.parse(fs.readFileSync(path.join(ROOT, 'scripts', 'regrind_answer_cases.json'), 'utf8'));
let bad = 0;
for (const c of C.find) {
  const r = findOrders(c.text, C.orders), got = r.hits.map(h => h.so_no);
  const ok = r.how === c.how && JSON.stringify(got) === JSON.stringify(c.so);
  if (!ok) bad++; console.log(ok ? '통과' : '실패', JSON.stringify(c.text.slice(0, 24)), r.how, got.join(','));
}
const pyOut = process.argv[2];   // python 결과(선택): 같은 입력에 같은 결과인지
if (pyOut && fs.existsSync(pyOut)) {
  const P = JSON.parse(fs.readFileSync(pyOut, 'utf8'));
  let diff = 0;
  for (const p of P.cases) { const r = findOrders(p.text, P.orders); if (r.how !== p.how || JSON.stringify(r.hits.map(h => h.so_no)) !== JSON.stringify(p.so)) diff++; }
  if (diff) bad++; console.log(diff ? '실패' : '통과', `실제 자료 ${P.cases.length}개 입력 — python 과 다른 결과 ${diff}개`);
}
console.log('결과:', bad ? `실패 ${bad}` : '모두 통과'); process.exit(bad ? 1 : 0);
