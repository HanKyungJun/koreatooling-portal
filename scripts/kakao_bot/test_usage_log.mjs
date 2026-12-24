// 시험 — 사용 기록: 메뉴 분류 · 직원만 기록 · 글 내용이 안 남음 · 저장 실패해도 답이 나감 (2026-12-24 Cowork)
// 사용: node scripts/kakao_bot/test_usage_log.mjs  (먼저 build_kakao_worker.py). 화면에 거래처 이름을 찍지 않는다
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..'), OUT = path.join(ROOT, 'outputs', 'kakao_bot');
const imp = f => import(pathToFileURL(path.join(OUT, f)).href);
await imp('engine.js');
const { handle } = await imp('kakao_skill.js'), { classify, usageRow, kstNow } = await imp('usage_log.js'), W = (await imp('worker.js')).default;
let fail = 0, n = 0; const ok = (c, m) => { n++; if (!c) { fail++; console.log('  ✖', m); } };
const rd = f => (fs.existsSync(f) ? fs.readFileSync(f, 'utf8') : null), SN = path.join(ROOT, 'erp', 'snapshot');
const js = f => { const t = rd(f); return t && JSON.parse(t); };
const ship = js(path.join(OUT, 'ship_names.json')), sales = js(path.join(SN, 'sales_orders.json')), items = rd(path.join(SN, 'sales_items.txt'));
if (!ship || !sales) { console.log('자료(ship_names.json · sales_orders.json)가 없어 멈춤'); process.exit(1); }
const now = new Date(String(sales.made).replace(' ', 'T').slice(0, 16) + ':00+09:00');
const env = { SKILL_PATH: 'p', ALLOWED_USERS: 'me, st', CUSTOMERS: `cu=${ship.orders[0].code}` };
const body = (u, id = 'me') => ({ userRequest: { utterance: u, user: { id } } });
const cl = (u, s = sales) => classify(u, handle(body(u), env, ship, now, s, items));
// 1) 정해 둔 답 — 글 → 메뉴 · 찾음
const so = sales.orders.find(o => !o.rg).so, rg = ship.orders[0].so, nm = sales.orders.find(o => o.nm && !/\d/.test(o.nm)).nm;
const E = [['사용법', '사용법', 1], ['취소', '처음 화면', 1], ['안녕', '처음 화면', 1], ['내 번호', '내 번호', 1], ['현황', '현황', 1], ['지연', '현황', 1], ['영업', '영업', 1], ['영업 수주', '영업', 1], ['영업 출하', '영업', 1],
  ['영업 미출하', '영업', 1], ['영업 오늘 출하 택배', '영업', 1], ['재연마', '재연마', 1], ['재연마 지연', '재연마', 1], ['재연마 미출하 2', '재연마', 1], [so, '번호 찾기', 1], [rg, '번호 찾기', 1], ['0000000000', '번호 찾기', 0], ['00000000000', '번호 찾기', 0],
  [nm, '거래처 찾기', 1], [`영업 ${nm}`, '거래처 찾기', 1], ['없는회사쀍뷁', '거래처 찾기', 0], ['영업 없는회사쀍뷁', '거래처 찾기', 0], ['견적', '견적', 1], ['평 4날 10파이 초경 코팅 / 5', '견적', 1], ['볼 10파이 5개', '견적', 1], ['10파이 5개', '견적', 1], ['SKD 엔드밀 10 / 2', '견적', 0], ['평 4날 10파이 초경 코팅 / 5\n볼 2날 6파이 초경 / 2', '견적', 1]];
for (const [u, m, f] of E) { const r = cl(u); ok(r[0] === m && r[1] === f, `「${u === nm || u.endsWith(nm) ? '(거래처)' : u}」 → ${r.join('/')} (기대 ${m}/${f})`); }
for (const [u, m] of [['지연', '재연마'], ['현황', '재연마'], ['취소', '처음 화면']]) ok(cl(u, null)[0] === m, `영업 자료 없을 때 「${u}」 → ${cl(u, null)[0]}`);
// 2) 버튼 · 목록 항목을 끝까지 눌러 봄 — 「기타」가 하나도 없어야
const seen = new Set(), q = ['취소', '현황', '영업', '재연마', '견적', '사용법', '지연', '미출하'], cnt = {}; let odd = 0;
while (q.length && seen.size < 1500) {
  const u = q.shift(); if (seen.has(u)) continue; seen.add(u);
  const r = handle(body(u), env, ship, now, sales, items), [m] = classify(u, r); cnt[m] = (cnt[m] || 0) + 1; if (m === '기타') odd++;
  (r.template.quickReplies || []).forEach(b => q.push(b.messageText));
  r.template.outputs.flatMap(o => (o.listCard ? [o.listCard] : o.carousel ? o.carousel.items : [])).flatMap(c => c.items).forEach(i => q.push(i.messageText));
}
ok(odd === 0, `분류 못 한 답 ${odd}가지`);
const names = [...new Set([...sales.orders, ...ship.orders].map(o => o.nm).filter(Boolean))]; let bad = 0; names.forEach(x => { if (cl(x)[0] !== '거래처 찾기') bad++; });
ok(bad <= names.length * 0.02, `거래처 이름 ${names.length}곳 중 다르게 분류 ${bad}곳`);
// 3) 직원만 · 칸 4개만
ok(usageRow(body('영업', 'x'), {}, env, now) === null && usageRow(body('견적', 'cu'), {}, env, now) === null && usageRow(body('견적', ''), {}, env, now) === null, '직원 아니면 기록 안 함');
ok(kstNow(new Date('2026-12-24T15:30:00Z')) === '2026-12-25 00:30:00', '한국 시각');
// 4) 서버 입구 — 기록 · 저장 실패 · 저장소 없음 · KV 읽기 실패
const kv = { get: async (k, t) => ({ orders: ship, sales, items })[k] ?? null };
const call = async (u, id, extra) => { const P = []; const r = await W.fetch(new Request('https://x/p', { method: 'POST', body: JSON.stringify(body(u, id)) }), { ...env, SHIP: kv, ...extra }, { waitUntil: p => P.push(p) }); const j = await r.json(); await Promise.all(P); return JSON.stringify(j); };
const got = [], db = { prepare: s => ({ bind: (...a) => ({ run: async () => { got.push([s, a]); } }) }) };
const base = await call(nm, 'me', {}), logged = await call(nm, 'me', { USE: db });
ok(base === logged, '기록을 켜도 답이 같음'); ok(got.length === 1 && got[0][1].length === 4 && got[0][1][1] === 'me' && got[0][1][2] === '거래처 찾기', '한 번에 한 줄 · 4칸');
ok(!JSON.stringify(got).includes(nm), '거래처 이름이 기록에 없음');
await call('영업', 'stranger', { USE: db }); await call('견적', 'cu', { USE: db }); ok(got.length === 1, '미등록 · 거래처는 기록 0');
ok(await call(nm, 'me', { USE: { prepare: () => { throw new Error('x'); } } }) === base, '저장 실패해도 답 같음');
ok(await call(nm, 'me', { USE: { prepare: () => ({ bind: () => ({ run: () => Promise.reject(new Error('한도')) }) }) } }) === base, '저장 거절돼도 답 같음');
console.log(`버튼 · 항목 ${seen.size}가지 — ${Object.entries(cnt).map(x => x.join(' ')).join(' · ')}\n거래처 이름 ${names.length}곳 중 다르게 분류 ${bad}곳`);
console.log(fail ? `불합격 ${fail} / ${n}` : `모두 통과 ${n}`); process.exit(fail ? 1 : 0);
