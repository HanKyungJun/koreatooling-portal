// 시험 — 스킬 응답을 견적 응답 도우미 엔진 결과와 대조 · 길이 한도 · 명단 · 걸린 시간 (2026-12-11 Cowork)
// 사용: node scripts/kakao_bot/test_kakao_skill.mjs  (먼저 build_kakao_worker.py)
import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const OUT = path.join(ROOT, 'outputs', 'kakao_bot');
const t0 = performance.now();
await import(pathToFileURL(path.join(OUT, 'engine.js')).href);
const tLoad = performance.now() - t0;
const { handle, FOOT } = await import(pathToFileURL(path.join(OUT, 'kakao_skill.js')).href);
const QH = globalThis.QuoteHelper;
const env = { ALLOWED_USERS: 'u-staff-1,u-staff-2' };
const req = (u, id = 'u-staff-1') => ({ userRequest: { utterance: u, user: { id, type: 'botUserKey' } } });
let fail = 0; const ok = (c, m) => { if (!c) { fail++; console.log('  ✖', m); } };
const texts = r => r.template.outputs.map(o => o.simpleText.text);

// 1) 명단
let r = handle(req('평 4날 10파이 초경 코팅 / 5', 'stranger'), env);
ok(texts(r)[0].startsWith('등록되지 않은'), '명단 밖 = 안내') ; ok(texts(r)[1] === 'stranger', '명단 밖 = 번호 표시'); ok(!JSON.stringify(r).includes('원'), '명단 밖 = 금액 없음');
r = handle(req('평 4날 10파이 초경 코팅 / 5'), {}); ok(texts(r)[0].startsWith('등록되지 않은'), '명단 비면 = 아무도 답 안 함');
// 2) 견적 대조 — 엔진 합계 · 줄 상태가 응답에 그대로
const cases = [
  '평 4날 10파이 초경 코팅 / 5',
  '1. 평 4날 D10 초경 일반코팅 / 5\n2. 볼 2날 R3 초경 / 2개\n3. 드릴 8.5 / 10',
  '10파이 2날 볼 고경도 / 3',
  '코너 4날 12파이 R1 초경 비코팅 / 7ea',
  'SKD 엔드밀 10 / 2',
  '엔드밀 아무거나 / 1',
  'HSS 4날 평 61파이 비코팅 / 1',
];
for (const c of cases) {
  const e = QH.quotePaste(c), t = texts(handle(req(c), env)), all = t.join('\n');
  ok(t[0].includes(`견적 ${e.lines.length}줄`), `줄 수: ${c}`);
  if (e.total != null) ok(t[0].includes(String(e.total).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '원'), `합계: ${c}`); else ok(t[0].includes('합계 없음'), `합계 없음: ${c}`);
  ok(t[0].includes(FOOT), `고정 문구: ${c}`);
  e.lines.forEach(l => { if (l.status === 'OK' && l.subtotal != null) ok(all.includes(String(l.subtotal).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '원'), `소계: ${l.spec}`); else ok(!(l.price && all.includes(String(l.price))) || l.status === 'OK', `OK 아닌 줄 금액 없음: ${l.spec}`); });
  ok(t.length <= 3 && t.every(x => x.length <= 1000) && t[0].length <= 500, `길이 한도: ${c}`);
  console.log('---', JSON.stringify(c)); t.forEach(x => console.log(x)); 
}
// 3) 긴 붙여넣기 — 말풍선 3개 · 1,000자 안 · 「나머지」
const long = Array.from({ length: 45 }, (_, i) => `평 4날 ${4 + (i % 12)}파이 초경 코팅 / ${i + 1}`).join('\n');
let tt = performance.now(); const tl = texts(handle(req(long), env)); const tLong = performance.now() - tt;
ok(tl.length <= 3 && tl.every(x => x.length <= 1000), '긴 붙여넣기 한도'); ok(tl[tl.length - 1].includes('나머지'), '긴 붙여넣기 = 나머지 안내');
// 4) 메뉴 · 출하
ok(texts(handle(req('사용법'), env))[0].includes('규격 / 수량'), '사용법'); ok(texts(handle(req('2612080075'), env))[0].includes('2027년 1월'), '수주번호 = 준비 중 안내');
ok(texts(handle(req('출하예상일'), env))[0].includes('2027년 1월'), '출하 버튼 = 준비 중'); ok(handle(req('견적'), env).template.quickReplies.length === 3, '바로가기 3개');
// 6) 사람별 권한 · 출하(2026-12-11, decisions 2026-12-11 (5)) — ship.json(build_ship_json.py) 이 있을 때
const fs = await import('node:fs');
const SP = path.join(OUT, 'ship.json');
if (fs.existsSync(SP)) {
  const ship = JSON.parse(fs.readFileSync(SP, 'utf8'));
  const byCode = {}; ship.orders.forEach(o => (byCode[o.code] = byCode[o.code] || []).push(o));
  const codes = Object.keys(byCode).sort((a, b) => byCode[b].length - byCode[a].length);
  const A = codes[0], B = codes[1];                      // 수주 많은 거래처 2곳(코드만)
  const envR = { ALLOWED_USERS: 'u-staff-1', CUSTOMERS: `u-cust-A=${A};u-cust-AB=${A}|${B}` };
  const t2 = (u, id, s = ship) => texts(handle(req(u, id), envR, s)).join('\n');
  const soA = byCode[A][0].so, soB = byCode[B][0].so;
  let x = t2('출하예상일', 'u-cust-A');
  ok(byCode[A].filter(o => o.stage !== '출고').every(o => x.includes(o.so)) || x.includes('나머지'), '거래처 A = 자기 출고 전 수주 모두 보임');
  ok((x.match(/   출고 /g) || []).length <= 5, '최근 출고는 5건까지');
  ok(!byCode[B].some(o => x.includes(o.so)), '거래처 A = B 수주 안 보임');
  ok(t2(soB, 'u-cust-A').includes('찾을 수 없습니다'), '거래처 A 가 B 수주번호 = 못 찾음');
  ok(t2(soA, 'u-cust-A').includes(soA), '거래처 A 가 자기 수주번호 = 보임');
  ok(!t2(`출하 ${B}`, 'u-cust-A').includes(soB), '거래처 A 가 「출하 B코드」 = 자기 것만');
  x = t2('출하예상일', 'u-cust-AB'); ok([A, B].every(c => byCode[c].filter(o => o.stage !== '출고').every(o => x.includes(o.so))) || x.includes('나머지'), '코드 2개 거래처 = 둘 다');
  ok(t2(soB, 'u-staff-1').includes(soB), '직원 = 아무 수주번호');
  ok(t2(`출하 ${B}`, 'u-staff-1').includes(soB), '직원 = 거래처 코드 목록');
  ok(t2('평 4날 10파이 초경 코팅 / 5', 'u-cust-A').includes('36,000원'), '승인 거래처 = 견적 됨');
  ok(t2('출하예상일', 'stranger').startsWith('등록되지 않은'), '미등록 = 안내만');
  ok(t2('출하예상일', 'u-cust-A', null).includes('2027년 1월'), '출하 자료 없음 = 준비 중');
  ok(texts(handle(req('출하예상일', 'u-cust-A'), envR, ship)).every(s => s.length <= 1000), '출하 답 길이 한도');
  const forbidden = ['거래처', '수량', '품명'].filter(k => JSON.stringify(ship).includes(`"${k}"`));
  ok(!forbidden.length, `ship.json 에 이름 · 수량 칸 없음 ${forbidden}`);
  console.log('--- 거래처 A 출하예상일(코드만)'); console.log(texts(handle(req('출하예상일', 'u-cust-A'), envR, ship)).join('\n'));
} else console.log('(ship.json 없음 — 출하 시험 건너뜀)');
// 5) 시간 — 한 줄 견적 100번 평균
tt = performance.now(); for (let i = 0; i < 100; i++) handle(req(cases[1]), env); const tAvg = (performance.now() - tt) / 100;
console.log(`\n엔진 읽기 ${tLoad.toFixed(1)} ms · 3줄 견적 평균 ${tAvg.toFixed(2)} ms · 45줄 ${tLong.toFixed(1)} ms`);
console.log(fail ? `불합격 ${fail}건` : '모두 통과');
process.exit(fail ? 1 : 0);
