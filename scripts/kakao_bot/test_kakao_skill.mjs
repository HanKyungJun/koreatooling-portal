// 시험 — 스킬 응답을 견적 응답 도우미 엔진 결과와 대조 · 길이 한도 · 명단 · 걸린 시간 (2026-12-11 Cowork)
// 사용: node scripts/kakao_bot/test_kakao_skill.mjs  (먼저 build_kakao_worker.py)
import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const OUT = path.join(ROOT, 'outputs', 'kakao_bot');
const t0 = performance.now();
await import(pathToFileURL(path.join(OUT, 'engine.js')).href);
const tLoad = performance.now() - t0;
const { handle, FOOT, canon } = await import(pathToFileURL(path.join(OUT, 'kakao_skill.js')).href);
const QH = globalThis.QuoteHelper;
const env = { ALLOWED_USERS: 'u-staff-1,u-staff-2' };
const req = (u, id = 'u-staff-1') => ({ userRequest: { utterance: u, user: { id, type: 'botUserKey' } } });
let fail = 0; const ok = (c, m) => { if (!c) { fail++; console.log('  ✖', m); } };
const cards = r => r.template.outputs.flatMap(o => o.listCard ? [o.listCard] : o.carousel ? o.carousel.items : []);
const texts = r => r.template.outputs.map(o => o.simpleText ? o.simpleText.text : cards({ template: { outputs: [o] } }).flatMap(c => c.items.map(i => `[${i.title}] ${i.description}`)).join('\n'));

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
ok(texts(handle(req('출하예상일'), env))[0].includes('2027년 1월'), '출하 버튼 = 준비 중'); ok(handle(req('견적'), env).template.quickReplies.length === 9, '「견적」 = 형상 버튼 9개(B안)');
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
  // 2026-12-16 공통 답 문장(scripts/regrind_answer.py) — decisions 2026-12-16 (1)
  const opn = ship.orders.filter(o => o.stage !== '출고');
  ok(opn.every(o => typeof o.ans === 'string' && o.ans.endsWith('.')), 'ship.json 출고 전 건마다 공통 답 문장(ans)');
  const ck = opn.find(o => o.chk); if (ck) ok(t2(ck.so, 'u-staff-1').includes('확인 뒤 안내드리겠습니다') && !t2(ck.so, 'u-staff-1').includes(' · 예상 '), '생산팀 확인 건 = 「확인 뒤 안내」(날짜 안 냄)');
  const dt = opn.find(o => !o.chk && o.eta); if (dt) ok(t2(dt.so, 'u-staff-1').includes(dt.ans), '날짜 건 = 공통 문장 그대로');
  console.log('--- 거래처 A 출하예상일(코드만)'); console.log(texts(handle(req('출하예상일', 'u-cust-A'), envR, ship)).join('\n'));
} else console.log('(ship.json 없음 — 출하 시험 건너뜀)');
// 7) B안 고르기(2026-12-11, decisions 2026-12-11 (6)) — 버튼이 보인 값 그대로 확정되는지 · 한도
{
  const PL = globalThis.PriceLookup;
  const qr = r => r.template.quickReplies || [];
  const W = n => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '원';
  // 7-1 공구 아닌 말 → 형상 버튼, 금액 없음
  for (const u of ['나래툴링', 'https://pf.kakao.com/_bxhFxmX', '엔드밀 아무거나 / 1']) {
    const r = handle(req(u), env); ok(texts(r)[0].includes('형상을 골라') && qr(r).length === 9 && !texts(r)[0].includes('원\n'), `공구 아닌 말 = 형상 버튼: ${u}`);
  }
  // 7-2 「/」 없는 수량
  ok(texts(handle(req('평 4날 10파이 초경 코팅 5개'), env)).join('\n').includes('36,000원'), '「5개」 수량 읽음');
  ok(texts(handle(req('드릴 9.5 2날 4개 코팅'), env)).join('\n').includes('44,800원'), '「4개」 수량 읽음(드릴)');
  // 7-3 후보 펼치기: 모든 버튼 → OK · 같은 품목 · 같은 개당 가격(엔진 후보와 대조)
  const shapes = ['평', '볼', '코너', '라핑평', '라핑볼', '라핑코너', '드릴', '리머'], dias = [3, 4, 6, 8, 9.5, 10, 12, 16, 20];
  let nList = 0, nBtn = 0, nEnd = 0;
  const corpus = [];
  for (const sh of shapes) for (const d of dias) { corpus.push(`${sh} ${d}파이`, `${sh} ${d}파이 4날`, `${sh} ${d}파이 일반코팅 / 3`, `${sh} ${d}파이 L120`, `${sh} ${d}파이 R1 옆날 / 2`, `HSS ${sh} ${d}파이`); }
  for (const u of corpus) {
    const r = handle(req(u), env), t = texts(r)[0], B = qr(r);
    ok(B.length <= 10 && texts(r).every(x => x.length <= 1000) && B.every(b => b.label.length <= 14), `한도: ${u}`);
    if (!/번호를 누르면/.test(t)) continue;
    nList++;
    const ln = QH.quotePaste(u.replace(/ (\d+)$/, '')).lines[0];
    const opts = ln.options.filter(o => o.status === 'OK' && o.price != null);
    ok(B.length === opts.length, `버튼 수 = OK 후보 수: ${u}`);
    B.forEach((b, i) => {
      nBtn++;
      ok(t.includes(W(opts[i].price)), `목록에 가격: ${u} ${i}`);
      const e = QH.quotePaste(b.messageText).lines[0];
      ok(e.status === 'OK' && e.name === opts[i].name && e.price === opts[i].price, `버튼 확정 = 후보: ${u} → ${b.messageText} (${e.status} ${e.name} ${e.price} / ${opts[i].name} ${opts[i].price})`);
      const r2 = handle(req(b.messageText), env), t2 = texts(r2).join('\n');
      ok(t2.includes(W(opts[i].price)) && !/번호를 누르면/.test(t2), `버튼 누른 뒤 = 확정 답: ${b.messageText}`);
      if (e.qty != null) { nEnd++; ok(t2.includes(W(opts[i].price * e.qty)), `확정 답 소계: ${b.messageText}`); }
    });
  }
  ok(nList > 50, `후보 펼치기 사례 ${nList}건`);
  // 7-4 형상 · 직경 버튼: 고른 값 들어가고 나머지 그대로
  let r = handle(req('4날 10파이 초경 코팅 / 5'), env);
  qr(r).forEach(b => { const q = PL.parseQuery(b.messageText.split(' / ')[0]); ok(q.blade === 4 && q.dia === 10 && q.coat === '일반코팅' && b.messageText.endsWith(' / 5'), `형상 버튼 값 유지: ${b.messageText}`); });
  r = handle(req('볼 R2 2날 고경도 3개'), env);
  qr(r).forEach(b => { const q = PL.parseQuery(b.messageText.split(' / ')[0]); ok(q.shape === '볼' && q.blade === 2 && q.r === 2 && q.coat === '고경도코팅' && q.dia != null && b.messageText.endsWith(' / 3'), `직경 버튼 값 유지: ${b.messageText}`); });
  // 7-5 canon 왕복 — 다시 읽어도 같은 해석
  const F = ['shape', 'blade', 'dia', 'r', 'mat', 'part', 'coat', 'lclass'];
  const rt = ['평 4날 10파이 초경 코팅', '코너 2날 12파이 r1 hss 옆날 고경도', '라핑볼 6파이 l160', '볼 8파이 전장 100 초과 밑옆날', '역r 4날 10파이', '날붙이초경 20파이 비코팅', '드릴 8.5 골수리', '테이퍼평 6파이'];
  for (const u of rt) { const a = PL.parseQuery(u), b = PL.parseQuery(canon(a)); ok(F.every(k => (a[k] ?? null) === (b[k] ?? null)), `canon 왕복: ${u} → ${canon(a)} ${JSON.stringify(F.map(k => [a[k], b[k]]))}`); }
  // 7-6 여러 줄: 코팅 확인 줄에 후보 가격 · 안내
  const m = texts(handle(req('평 6파이 / 2\n볼 10파이 4날 / 1'), env)).join('\n');
  ok(m.includes('4,600원') && m.includes('따로 보내면 버튼'), '여러 줄 = 후보 가격 · 고르기 안내');
  console.log(`B안: 후보 펼치기 ${nList}건 · 버튼 ${nBtn}개 확정 대조 · 소계 ${nEnd}건`);
}
// 8) 2026-12-18 직원 할인가 한 줄 — env.DISCOUNT_RATE(시험 값 0.6 · 0.85 — 실제 값과 무관, 실제 값은 Cloudflare 비밀 값에만)
{
  const { rateOf } = await import(pathToFileURL(path.join(OUT, 'kakao_skill.js')).href);
  const W = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '원';
  ok(rateOf({DISCOUNT_RATE: '0.85'}) === 0.85 && rateOf({DISCOUNT_RATE: '.6'}) === 0.6, '율 읽기');
  ['', 'x', '1', '0', '1.2', '85', '0.85a', '-0.5'].forEach(s => ok(rateOf({DISCOUNT_RATE: s}) === null, `잘못된 율 = 꺼짐: ${JSON.stringify(s)}`));
  const exp = (p, r) => { const v = Math.round(p * r * 1000) / 1000; return Math.ceil(v / 10 - 1e-9) * 10; };   // 엑셀 ROUNDUP(p×r, -1) 를 다른 방법으로
  for (const rate of ['0.6', '0.85']) {
    const envD = { ALLOWED_USERS: 'u-staff-1', CUSTOMERS: 'u-cust=104275', DISCOUNT_RATE: rate }, R = Number(rate);
    let nLine = 0;
    for (const c of cases) {
      const e = QH.quotePaste(c), t = texts(handle(req(c), envD)), all = t.join('\n');
      ok(t[0].includes(FOOT) && t.length <= 3 && t.every(x => x.length <= 1000) && t[0].length <= 500, `할인 켬 — 고정 문구 · 길이: ${c}`);
      const okL = e.lines.filter(l => l.status === 'OK' && l.price != null && l.qty != null && l.subtotal != null);
      okL.forEach(l => { ok(l.subtotal === l.price * l.qty, `정가 소계 = 개당 × 수량: ${l.spec}`); ok(all.includes(`할인 ×${R} · 개당 ${W(exp(l.price, R))} = ${W(exp(l.price, R) * l.qty)}`), `할인 줄(×${R}): ${l.spec}`); nLine++; });
      if (okL.length) ok(t[0].includes(`할인 ×${R} 합계 ${W(okL.reduce((s, l) => s + exp(l.price, R) * l.qty, 0))}`), `할인 합계(×${R}): ${c}`);
      else ok(!t[0].includes('할인 ×'), `OK 줄 없으면 할인 합계 없음: ${c}`);
      const tc = texts(handle(req(c, 'u-cust'), envD)).join('\n');   // 승인 거래처 — 할인가 없음
      ok(!tc.includes('할인 ×') && !tc.includes(String(R)), `거래처에는 할인 안 보임: ${c}`);
    }
    const s = texts(handle(req('평 4날 10파이 초경 코팅'), envD))[0], ln = QH.priceLine('평 4날 10파이 초경 코팅', null, '');
    ok(s.includes(`개당 ${W(ln.price)}\n할인 ×${R} 개당 ${W(exp(ln.price, R))}`), `한 줄 수량 고르기 = 할인 개당(×${R})`);
    ok(!texts(handle(req('평 4날 10파이 초경 코팅'), envD) && handle(req('평 4날 10파이 초경 코팅', 'stranger'), envD)).join('').includes('할인'), '명단 밖 = 할인 없음');
    console.log(`할인 ×${R}: 줄 ${nLine}개 대조`); if (rate === '0.85') { console.log('--- 직원 · 할인 켬 예'); console.log(texts(handle(req(cases[1]), envD)).join('\n')); console.log(s); }
  }
  ok(!texts(handle(req(cases[1]), env)).join('').includes('할인 ×'), '율 없음 = 할인 줄 없음(지금과 같음)');
}
// 9) 2026-12-24 C안 현황판형 — 현황 · 목록 · 쪽 넘김 · 오래된 자료 · 권한
{
  const at = s => new Date(s + '+09:00'), NOW = at('2026-12-24T10:30:00');
  const O = (so, code, date, stage, out, dl = 0) => ({ so, code, date, stage, out, dl, ans: '확인 뒤 안내드리겠습니다.', chk: true });
  const S = { made: '2026-12-24 10:09', orders: [
    O('2612010001', '100001', '2026-12-01', '출고', '2026-12-24'), O('2612010002', '100002', '2026-12-02', '출고', '2026-12-23'),
    O('2612010003', '100001', '2026-12-03', '출고', '2026-12-21'), O('2612010004', '100002', '2026-12-04', '출고', '2026-12-20'),
    O('2612240005', '100001', '2026-12-24', '접수', null), O('2612010006', '100002', '2026-12-05', '출고(일부)', '2026-12-24', 2),
    ...Array.from({ length: 23 }, (_, i) => O(String(2611000100 + i), '100002', '2026-11-10', '작업 중', null, i < 12 ? i + 1 : 0)) ] };
  const envB = { ALLOWED_USERS: 'u-staff-1', CUSTOMERS: 'u-cust=100001' };
  const go = (u, id = 'u-staff-1', s = S, n = NOW) => handle(req(u, id), envB, s, n), T = (...a) => texts(go(...a)).join('\n'), Q = (...a) => go(...a).template.quickReplies;
  let x = T('현황');
  for (const w of ['오늘 출하 1건', '어제 출하 1건', '이번 주 출하 3건', '오늘 접수 1건', '미출하 25건', '지연 13건', '12-24 10:09 기준']) ok(x.includes(w), `현황: ${w}`);
  ok(Q('현황').length === 6 && Q('현황').every(b => !texts(handle(req(b.messageText), envB, S, NOW))[0].includes('형상')), '현황 버튼 6개 = 모두 목록으로');
  for (const [u, w] of [['오늘 출하 몇 건이야?', '오늘 출하 1건'], ['금일 출고', '오늘 출하 1건'], ['이번주 출하', '이번 주 출하 3건'], ['오늘 수주', '오늘 접수 1건'], ['미출고', '미출하 25건'], ['납기 지연', '지연 13건']]) ok(T(u).startsWith(w), `말 바꿔 묻기: ${u}`);
  ok(T('지연').includes('[거래처 100002] 2611000111 · 12일 · 작업 중') && T('지연').indexOf('12일') < T('지연').indexOf('11일'), '지연 = 오래된 순');
  const seen = new Set(); let u = '미출하', n = 0;
  while (u && n++ < 9) { const r = go(u); (texts(r).join('\n').match(/\d{10}/g) || []).forEach(s => seen.add(s)); const b = r.template.quickReplies.find(b => b.label.startsWith('다음')); u = b && b.messageText; }
  ok(n === 2 && seen.size === 25, `미출하 쪽 넘김 = 빠짐 · 겹침 없음(${n}쪽 ${seen.size}건)`); ok(T('미출하 99').includes('2/2쪽'), '없는 쪽 = 마지막 쪽');
  x = T('현황', 'u-staff-1', S, at('2026-12-25T08:00:00')); ok(x.includes('오늘 출하 — 자료 없음') && x.includes('어제 출하 1건') && x.includes('아직 올라오지'), '어제 자료 = 오늘은 「자료 없음」');
  x = T('현황', 'u-staff-1', S, at('2026-12-28T08:00:00')); ok(x.includes('어제 출하 — 자료 없음') && x.includes('이번 주 출하 0건'), '며칠 지난 자료 = 어제도 「자료 없음」');
  ok(T('현황', 'u-staff-1', S, at('2026-12-24T00:10:00')).includes('오늘 출하 1건'), '자정 직후 한국 날짜');
  for (const w of ['현황', '지연', '오늘 출하']) { x = T(w, 'u-cust'); ok(!x.includes('100002') && !/26110001|2612010002/.test(x) && !x.includes('재연마 현황'), `승인 거래처 = 자기 수주만: ${w}`); ok(T(w, 'stranger').startsWith('등록되지 않은'), `미등록 = 안내만: ${w}`); }
  ok(T('현황', 'u-staff-1', null).includes('2027년 1월'), '자료 없음 = 준비 중'); ok(!JSON.stringify(Q('사용법', 'u-cust')).includes('현황') && JSON.stringify(Q('사용법')).includes('현황'), '「현황」 버튼 = 직원만');
  ok(T('평 4날 10파이 초경 코팅 / 5').includes('36,000원'), '견적은 그대로'); ok(!T('오늘 출하 예정').startsWith('오늘 출하 1건'), '「예정」 질문 = 출하 건수로 답하지 않음(출하 예정 목록)');
  // 목록 카드(decisions 2026-12-24 (3)) — 카카오 한도 · 누르면 그 수주 답
  for (const w of ['오늘 출하', '이번 주 출하', '미출하', '미출하 2', '지연', '오늘 접수']) {
    const r = go(w), c = cards(r), car = r.template.outputs.some(o => o.carousel);
    ok(r.template.outputs.length <= 3 && c.length >= 1 && c.length <= 5 && c.every(v => v.header.title && v.items.length >= 1 && v.items.length <= (car ? 4 : 5)), `카드 한도: ${w} ${c.length}장`);
    ok(c.flatMap(v => v.items).every(i => i.title && i.action === 'message' && T(i.messageText).includes(i.messageText) && T(i.messageText).includes(i.title) && T(i.messageText).includes('12-24 10:09 기준')), `누르면 그 수주 답: ${w}`);
  }
  x = T('2611000111'); ok(x.includes('단계: 작업 중\n지연: 12일(영업일)\n예상 출고: 생산팀 확인 필요') && x.includes('고객 답변용: 확인 뒤'), '직원 상세 = 지연 일수 · 확인 필요');
  x = T('2612010001'); ok(x.includes('출고 끝 · 12-24') && !x.includes('고객 답변용') && !x.includes('지연'), '직원 상세 = 출고 끝');
  x = T('2612010001', 'u-cust'); ok(!x.includes('고객 답변용') && x.startsWith('출하예상일'), '승인 거래처 답은 그대로'); ok(!T('2612240005', 'u-cust').includes('지연:'), '거래처에 지연 일수 안 보임');
  ok(cards(go('어제 출하', 'u-staff-1', { ...S, orders: [] })).length === 0, '0건 = 카드 없이 글만');
  // 말 알아듣기(2026-12-24) — 한경준님이 실제로 보낸 말 포함
  {
    const N = { made: S.made, orders: [ { ...S.orders[4], nm: '가온기공(안산)', eta: '2027-01-07', late: '2027-01-14', chk: false, ans: '1월 7일 출고 예정입니다.' }, { ...S.orders[0], nm: '가온기공(안산)' }, { ...S.orders[6], nm: '다라정밀' }, { ...S.orders[7], nm: '다라코팅' }, { ...S.orders[1], nm: '평화툴(주)' } ] };
    const G = (u, id) => T(u, id || 'u-staff-1', N);
    for (const w of ['취소', '초기화', '처음으로', '처음', '메뉴', '안녕']) ok(G(w).startsWith('무엇을 찾으세요') && !G(w).includes('형상'), `처음 화면: ${w}`);
    for (const w of ['가온기공 납기 체크', '가온기공', '가온', '가온기공은 언제 나가', '가온기공납기', '가온기공 출하예상', '가온기공 현황']) { const v = G(w); ok(v.startsWith('가온기공(안산)\n출고 전 1건 · 최근 출고 1건') && v.includes('[수주 2612240005] 접수 · 예상 1월 7일'), `이름 찾기: ${w}`); }
    ok(G('다라').startsWith('거래처 2곳') && G('다라').includes('[다라정밀]'), '이름 여러 곳'); ok(G('평화툴').startsWith('평화툴(주)'), '공구 말로 시작하는 이름');
    ok(G('없는상사 납기').includes('못 찾았습니다') && !G('없는상사 납기').includes('형상'), '없는 이름 = 못 찾음 안내');
    for (const w of ['출하예상', '출하 예정', '출하예상일', '납기 체크', '오늘 출하 예정']) ok(G(w).startsWith('출하 예정 1건'), `출하 예정: ${w}`);
    ok(G('지연').startsWith('지연') && G('현황').startsWith('재연마 현황') && G('오늘 출하').startsWith('오늘 출하'), '목록 말은 이름보다 먼저 그대로');
    for (const w of ['평 초경 코팅', '드릴']) ok(!G(w).includes('못 찾') && !G(w).includes('다라코팅'), `공구 말은 견적으로: ${w}`);
    ok(G('평 4날 10파이 초경 코팅 / 5').includes('36,000원') && G('견적').includes('형상'), '견적 그대로');
    for (const w of ['가온기공 납기 체크', '다라', '가온', '출하예상']) for (const id of ['u-cust', 'stranger']) ok(!/가온기공\(안산\)|다라정밀|다라코팅/.test(G(w, id)), `남에게 이름 안 보임: ${w} ${id}`);
    ok(Q('사용법').length <= 10 && T('사용법').length <= 500, '사용법 500자 안');
  }
  // 거래처 이름 — 자료에 nm 이 있을 때만 · 직원 목록에서만
  const SN = { ...S, orders: S.orders.map(o => ({ ...o, nm: o.code === '100001' ? '가나공구' : '다라정밀' })) };
  ok(T('지연', 'u-staff-1', SN).includes('[다라정밀] 2611000111 · 12일 · 작업 중') && !T('지연', 'u-staff-1', SN).includes('100002'), '이름 자료 = 이름 먼저');
  for (const w of ['현황', '지연', '출하예상일', '2612010002', '출하 100002']) for (const id of ['u-cust', 'stranger']) ok(!/다라정밀|가나공구/.test(T(w, id, SN)), `거래처 · 미등록에게 이름 안 보임: ${w} ${id}`);
  const NP = path.join(OUT, 'ship_names.json');
  if (fs.existsSync(NP)) { const s = JSON.parse(fs.readFileSync(NP, 'utf8')), n3 = at(s.made.replace(' ', 'T') + ':00'); for (const w of ['오늘 출하', '이번 주 출하', '미출하', '지연']) { const L = texts(go(w, 'u-staff-1', s, n3))[0]; ok(L.length <= 500, `이름 넣은 실제 목록 500자 안: ${w} ${L.length}자`); } }
  // 실제 자료 — ship.json 답 = as_tracker.json 을 따로 센 값
  const AT = path.join(ROOT, 'erp', 'snapshot', 'as_tracker.json');
  if (fs.existsSync(SP) && fs.existsSync(AT)) {
    const s = JSON.parse(fs.readFileSync(SP, 'utf8')), a = JSON.parse(fs.readFileSync(AT, 'utf8'));
    if (s.made === a['만든시각_KST']) {
      const L = a['수주'].filter(v => !v['보류'] && !v['정리필요']), day = s.made.slice(0, 10), n2 = at(s.made.replace(' ', 'T') + ':00');
      x = T('현황', 'u-staff-1', s, n2); const E = { '오늘 출하': L.filter(v => v['단계'] === '출고' && v['출고일'] === day).length, '오늘 접수': L.filter(v => v['접수일'] === day).length, '미출하': L.filter(v => v['단계'] !== '출고').length, '지연': L.filter(v => v['지연']).length };
      for (const k in E) ok(x.includes(`\n${k} ${E[k]}건`), `실제 자료 ${k} ${E[k]}건`);
      for (const w of ['현황', '이번 주 출하', '미출하', '미출하 4', '지연']) { const r = go(w, 'u-staff-1', s, n2); ok(texts(r)[0].length <= 500 && r.template.quickReplies.length <= 10 && r.template.quickReplies.every(b => b.label.length <= 14), `한도(500자 · 버튼 10개): ${w}`); const c = cards(r); ok(c.length <= 5 && c.every(v => v.items.length <= 5), `실제 자료 카드 한도: ${w}`); }
      console.log('--- 현황(실제 자료)'); console.log(x); console.log(T('지연', 'u-staff-1', s, n2));
    } else console.log('(ship.json 과 as_tracker.json 시각이 달라 실제 자료 대조 건너뜀 — build_ship_json.py 다시)');
  }
}
// 5) 시간 — 한 줄 견적 100번 평균
tt = performance.now(); for (let i = 0; i < 100; i++) handle(req(cases[1]), env); const tAvg = (performance.now() - tt) / 100;
console.log(`\n엔진 읽기 ${tLoad.toFixed(1)} ms · 3줄 견적 평균 ${tAvg.toFixed(2)} ms · 45줄 ${tLong.toFixed(1)} ms`);
console.log(fail ? `불합격 ${fail}건` : '모두 통과');
process.exit(fail ? 1 : 0);
