/* 카톡 봇 스킬 응답 — 견적(공표 정가) · 출하예상일(준비 중) (2026-12-11 Cowork)
 * 명세: wiki/projects/Claude-3기/카톡봇-견적-출하예상-명세.md · decisions 2026-12-11 (2)
 * 견적 판정은 견적 응답 도우미와 같은 엔진(QuoteHelper.quotePaste) — 새 계산 없음. 정가 기준 — 직원에게만 고정 할인율 한 줄(2026-12-18, 아래), 거래처별 단가 없음.
 * 입력: 오픈빌더 스킬 요청 JSON(userRequest.utterance · userRequest.user.id) → 출력: 스킬 응답 JSON(version 2.0).
 * 한도(카카오 스킬 가이드): 출력 1 ~ 3개 · simpleText 1,000자(500자 넘으면 접힘) · quickReplies 10개 이하 · 5초 안 응답.
 * 2026-12-11 B안(decisions 2026-12-11 (6)): 한 줄 입력은 빠진 형상 · 직경을 버튼으로, 날수 · 코팅 후보는 가격과 함께 펼쳐 번호 버튼으로 — single()
 * 직원 명단: env.ALLOWED_USERS(쉼표로 나눈 user.id). 비어 있으면 아무에게도 견적을 답하지 않고 등록 안내만.
 * 2026-12-11 사람별 권한(decisions 2026-12-11 (5)): 직원 = 견적 + 출하 전체(수주번호 · 거래처 코드) /
 *   승인 거래처 = env.CUSTOMERS(「user.id=코드1|코드2;user.id=코드」) — 견적 + 자기 거래처 코드 수주만 / 그 밖 = 등록 안내만.
 *   출하 자료(ship) = worker_entry 가 KV(SHIP, 키 orders)에서 읽어 넘김 — build_ship_json.py 가 만든 최소 칸
 *   {made, orders:[{so, code, date, stage, eta, late, out, ans, chk, dl}]}(거래처 이름 · 품목 · 수량 · 금액 없음). 없으면 「2027년 1월부터」 안내.
 *   2026-12-16: 출고 전 건은 ans(공통 답 문장 — scripts/regrind_answer.py)를 그대로 보여 줌. ans 가 없는 옛 자료는 예전 방식(decisions 2026-12-16 (1)).
 * 2026-12-18 할인가 한 줄(한경준님 요청): 직원에게만 「할인 ×율 개당 …」 한 줄을 더 보여 줌. 율은 env.DISCOUNT_RATE(Cloudflare 비밀 값 —
 *   대외비라 코드 · 위키 · git 에 적지 않음). 0 초과 1 미만 숫자일 때만 켜짐. 개당 = 정가 × 율 10원 올림(ROUNDUP(정가×할인율, -1), CLAUDE.md §4-1),
 *   소계 = 할인 개당 × 수량. 승인 거래처 · 명단 밖 사람에게는 절대 안 보임.
 */
const FOOT = '※ 공표 정가 기준 예상 금액(할인 적용 전 · 부가세 별도)이며 실제 견적은 담당자 확인 뒤 안내드립니다.';  // decisions 2026-12-10 (2)
const MAX = 1000, FOLD = 500, MAX_LINES = 30, MAX_READ = 40;
const QR = [['견적', '견적'], ['출하예상일', '출하예상일'], ['사용법', '사용법']]
  .map(([label, text]) => ({label, action: 'message', messageText: text}));
const CIRC = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳';
const won = n => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '원';
const num = (i) => i < CIRC.length ? CIRC[i] : `(${i + 1})`;
/* 2026-12-18 직원 할인가 — handle() 이 요청마다 정함(직원 + 율 있음일 때만, 그 밖 null). 동기 처리라 요청끼리 섞이지 않음 */
let DR = null;
let STAFF = false;   // 2026-12-24 직원이면 아래 바로가기에 「현황」을 더함 — handle() 이 요청마다 정함
function rateOf(env) { const s = String((env && env.DISCOUNT_RATE) || '').trim(); if (!/^0?\.\d{1,4}$/.test(s)) return null; const r = Number(s); return r > 0 && r < 1 ? r : null; }
const dUnit = p => Math.ceil(p * Math.round(DR * 10000) / 100000) * 10;   // 정수 계산 — 부동소수 오차로 10원 더 올라가는 일 방지
const dTag = () => `할인 ×${DR}`;
const DFOOT = () => (DR ? `\n※ 할인가 = 사내 고정 할인율(×${DR}) · 10원 올림 — 직원 참고용` : '');

const USAGE = [
  '재연마 견적 · 출하예상일 조회 (사내 시험판)',
  '',
  '■ 견적 — 문의 내용을 줄마다 「규격 / 수량」으로 붙여 넣기',
  '예) 평 4날 10파이 초경 코팅 / 5',
  '    볼 2날 6파이 초경 / 2개',
  '    드릴 8.5 / 10',
  '',
  '■ 출하예상일 — 수주번호 10자리(예: 2612080075) · 「출하 거래처코드」',
  '   (승인 거래처는 「출하예상일」만 누르면 보낸 제품 목록 · 2027년 1월 시작 예정)',
].join('\n');

const HOME_QR = ['현황', '지연', '미출하', '출하 예정', '견적', '사용법'].map(t => ({label: t, action: 'message', messageText: t}));
const USAGE_ST = [
  '이렇게 물어보세요 (직원용)', '',
  '■ 거래처 — 이름만 보내기', '예) ○○기공 · ○○기공 납기 체크', '',
  '■ 수주번호 — 10자리', '예) 2612080075', '',
  '■ 목록', '현황 · 오늘 출하 · 어제 출하 · 이번 주 출하 · 오늘 접수 · 미출하 · 지연 · 출하 예정', '',
  '■ 견적 — 「규격 / 수량」', '예) 평 4날 10파이 초경 코팅 / 5', '',
  '■ 처음 화면 — 처음으로 · 취소 · 메뉴'].join('\n');
const HOME = '무엇을 찾으세요?\n거래처 이름이나 수주번호를 보내거나, 아래 버튼을 눌러 주세요.';
const HOME_RE = /^(처음|처음으로|처음화면|취소|초기화|메뉴|홈|시작|그만|뒤로|리셋|종료|안녕|안녕하세요)$/;
/* 2026-12-24 거래처 이름으로 찾기(직원만 · 자료에 nm 이 있을 때) — 숫자가 섞인 글은 규격 · 수주번호로 보고 여기서 안 찾음 */
const normNm = s => String(s || '').replace(/\(주\)|㈜|주식회사|\(유\)|유한회사|\s+/g, '').toLowerCase();
const coreNm = s => normNm(s).replace(/_.*$/, '').replace(/\(.*?\)/g, '');
const ASKW = /^(납기|출하|출고|예상|예정|체크|확인|조회|언제|진행|상황|상태|현황|지연|미출하|미출고|재연마|수주|접수|거래처|오늘|금일|어제|이번|이번주|금주|주|건|몇|좀|어디까지|됐|됐어|돼|되|나가|나가요|나와|나왔어|해줘|알려줘|보여줘|부탁|해|줘|일|은|는|이|가|요)+$/;
const TOOLW = /^(평|볼|코너|드릴|리머|라핑|챔퍼|테이퍼|초경|하이스|hss|skd|일반|고경도|비코팅|코팅|일반코팅|고경도코팅|엔드밀|밑날|옆날|견적|단가|가격|아무거나)+$/i;
function nameWords(text) { return String(text).split(/[\s,·?!.~]+/).map(normNm).filter(w => w.length >= 2 && !ASKW.test(w) && !TOOLW.test(w)); }
function findNames(text, ship) {
  const names = [...new Set(ship.orders.map(o => o.nm).filter(Boolean))], t = normNm(text);
  const full = names.filter(n => coreNm(n).length >= 2 && t.includes(coreNm(n)));
  if (full.length) { const mx = Math.max(...full.map(n => coreNm(n).length)); return full.filter(n => coreNm(n).length === mx); }
  const ws = nameWords(text).map(w => [w, w.replace(/(은|는|이|가|꺼|거|납기|출하|현황)$/, '')]).map(a => a.filter(w => w.length >= 2));
  return ws.length ? names.filter(n => ws.every(a => a.some(w => normNm(n).includes(w)))) : [];
}
function reply(texts, quick = true) {
  const outputs = texts.filter(Boolean).slice(0, 3).map(t => ({simpleText: {text: t.length > MAX ? t.slice(0, MAX - 1) + '…' : t}}));
  const template = {outputs};
  if (quick) template.quickReplies = Array.isArray(quick) ? quick : (STAFF ? HOME_QR : QR);
  return {version: '2.0', template};
}

function lineText(ln, i) {
  const q = ln.qty != null ? ` × ${ln.qty}` : '';
  const head = `${num(i)} ${ln.status === 'OK' ? '✔' : ln.status === '대상 아님' ? '✖' : '⚠'} ${String(ln.spec).trim()}${q}`;
  let body;
  if (ln.status === 'OK') {
    body = ln.subtotal != null ? `${ln.name} · 개당 ${won(ln.price)} = ${won(ln.subtotal)}` : `${ln.name} · 개당 ${won(ln.price)} (수량 확인 필요)`;
    if (DR && ln.price != null) body += `\n   ${dTag()} · 개당 ${won(dUnit(ln.price))}` + (ln.qty != null && ln.subtotal != null ? ` = ${won(dUnit(ln.price) * ln.qty)}` : '');
  } else if (ln.status === '코팅 확인') {
    const QH = globalThis.QuoteHelper, why = (QH.missingText(ln) || '코팅 종류 확인 필요');
    const op = ln.options.filter(o => o.status === 'OK' && o.price != null), P = op.map(o => QH.nameParts(o.name));
    const dk = [0, 5].filter(i => new Set(P.map(x => x[i])).size > 1);
    body = op.length ? `${why} — ` + op.map((o, i) => `${dk.map(k => k === 5 ? (COAT_SHORT[P[i][5]] || P[i][5]) : P[i][k]).join(' ')} ${won(o.price)}`).join(' · ')
      : `${why} — 후보 ${ln.options.length}개`;   // 2026-12-11 후보 가격을 줄에 바로(B안)
  } else {
    body = `${ln.status} — ${ln.note || '담당자 확인'}`;
  }
  return `${head}\n   ${body}`;
}

/* 줄 글들을 1,000자 말풍선 최대 n개로. 못 담은 줄 수를 돌려준다 */
function pack(parts, nBubbles) {
  const out = []; let cur = '', used = 0;
  for (const p of parts) {
    const add = cur ? '\n' + p : p;
    if ((cur + add).length <= MAX - 40) { cur += add; used++; continue; }
    if (out.length + 1 >= nBubbles) break;
    out.push(cur); cur = p; used++;
  }
  if (cur) out.push(cur);
  return {bubbles: out, left: parts.length - used};
}

/* ── 2026-12-11 B안 「후보 펼치기」(decisions 2026-12-11 (6)) ───────────────────
 * 한 줄 입력이면: 형상 · 직경이 빠졌으면 그것을 버튼으로 묻고, 날수 · 코팅이 빠졌으면 정가표에 있는 후보를 가격과 함께 쭉 보여 주고 번호 버튼으로 고른다.
 * 버튼은 고른 값을 붙인 규격 전체를 다시 보낸다 — 서버에 대화 상태를 두지 않음(오픈빌더 컨텍스트 설정 없음). 금액은 엔진 값 그대로(새 계산 없음).
 * 후보 목록에는 정가표 OK 후보만(「확인 필요」 · 「없음」은 고르지 않음 — 2026-12-10 고르기 규칙). 드릴 4날처럼 값 없는 후보는 빠진다. */
const SHAPE_BTN = [['평', '평'], ['볼', '볼'], ['코너R', '코너'], ['드릴', '드릴'], ['리머', '리머'], ['라핑평', '라핑평'], ['라핑볼', '라핑볼'], ['라핑코너', '라핑코너'], ['챔퍼', '챔퍼']];
const DIAS = [3, 4, 5, 6, 8, 10, 12, 16, 20];
const QTYS = [1, 2, 3, 5, 10, 20];
const COAT_SHORT = {'비코팅': '비코팅', '일반 코팅': '일반', '고경도 코팅': '고경도'};
const COAT_WORD = {'비코팅': '비코팅', '일반코팅': '일반코팅', '고경도코팅': '고경도코팅', '일반 코팅': '일반코팅', '고경도 코팅': '고경도코팅'};
const btn = (label, text) => ({label, action: 'message', messageText: text});
const START = '견적할 공구 형상을 골라 주세요.\n여러 개면 줄마다 「규격 / 수량」으로 한꺼번에 붙여 넣어도 됩니다.';
function startMenu(head) { return reply([(head ? head + '\n\n' : '') + START], SHAPE_BTN.map(([l, s]) => btn(l, s))); }

/* 「/」 없이 쓴 수량 — 「5개」 「4 ea」 「3자루」 → 「… / 5」(날수 · 직경과 헷갈리지 않게 단위가 붙은 숫자만) */
const UNIT_RE = /(^|\s)(\d{1,5})\s*(개|ea|pcs|pc|자루|본)(?=\s|$)/i;
function normQty(text) {
  return String(text).split(/\r?\n/).map(ln => {
    if (ln.indexOf(' / ') >= 0 || ln.indexOf('\t') >= 0) return ln;
    const m = ln.match(UNIT_RE); if (!m) return ln;
    const rest = (ln.slice(0, m.index) + m[1] + ln.slice(m.index + m[0].length)).replace(/\s+/g, ' ').trim();
    return rest ? `${rest} / ${m[2]}` : ln;
  }).join('\n');
}

/* 해석 결과 → 다시 읽히는 짧은 규격 글(직경을 맨 앞 — 「역r」 뒤 숫자를 R 로 읽는 일 방지). 재질 초경 · 가공부 밑날은 기본값이라 생략 */
function canon(q) {
  const PL = globalThis.PriceLookup, g = PL.g, LR = (PL.data().length_rule) || {long_gt: 100, exlong_gt: 150};
  const a = [];
  if (q.dia != null) a.push(`${g(q.dia)}파이`);
  if (q.shape) a.push(q.shape);
  if (q.blade) a.push(`${q.blade}날`);
  if (q.r != null) a.push(`R${g(q.r)}`);
  if (q.mat === 'HSS') a.push('HSS');
  if (q.part && q.part !== '밑날') a.push(q.part);
  if (q.coat) a.push(COAT_WORD[q.coat] || q.coat);
  if (q.L != null) a.push(`L${g(q.L)}` + ((q.lclass === 'long' && q.L <= LR.long_gt) || (q.lclass === 'exlong' && q.L <= LR.exlong_gt) ? ' 초과' : ''));
  return a.join(' ');
}
function summary(q, qn) {
  const PL = globalThis.PriceLookup;
  return [q.blade && `${q.blade}날`, q.shape, q.dia != null && `Ø${PL.g(q.dia)} mm`, q.r != null && `R${PL.g(q.r)}`, q.mat, q.part !== '밑날' && q.part,
    q.coat && (PL.COAT_LABEL[q.coat] || q.coat), q.L != null && `전장 ${PL.g(q.L)}`, qn != null && `${qn}개`].filter(Boolean).join(' · ');
}

/* 한 줄 입력 → 고르기 답. 고르기가 필요 없으면 null(원래 견적 답) */
function single(line, depth) {
  const QH = globalThis.QuoteHelper, PL = globalThis.PriceLookup;
  const p = QH.parsePaste(line)[0];
  if (!p || p.mat) return null;                                   // SKD 등 — 원래 답(대상 아님)
  const q = QH.qty(p.qtyText);
  if (p.qtyText && q == null) return null;                         // 수량을 못 읽음 — 원래 답이 이유를 보여 줌
  const tail = q != null ? ` / ${q}` : '';
  const pq = PL.parseQuery(p.spec);
  if (pq.missing.length) {
    if (pq.dia == null && !pq.shape && !pq.blade && !pq.coat && pq.r == null && pq.L == null)
      return startMenu(`「${p.spec.slice(0, 30)}」에서 공구 규격을 못 읽었습니다.`);
    const sum = summary(pq, q);
    if (!pq.shape) return reply([`${sum}\n형상을 골라 주세요.`], SHAPE_BTN.map(([l, s]) => btn(l, canon(Object.assign({}, pq, {shape: s})) + tail)));
    return reply([`${sum}\n직경을 골라 주세요. 다른 크기는 「${canon(Object.assign({}, pq, {dia: 7}))}」처럼 보내 주세요.`],
      DIAS.map(d => btn(`Ø${d}`, canon(Object.assign({}, pq, {dia: d})) + tail)));
  }
  const ln = QH.priceLine(p.spec, q, '');
  if (ln.status === 'OK' && q == null && ln.price != null) {
    const note = /할증/.test(ln.src || '') ? `\n${ln.src}` : '';
    const dl = DR ? `\n${dTag()} 개당 ${won(dUnit(ln.price))}` : '';
    return reply([`✔ ${ln.name}\n개당 ${won(ln.price)}${dl}${note}\n수량을 골라 주세요. 다른 수량은 「${canon(pq)} / 7」처럼 보내 주세요.\n\n${FOOT}${DFOOT()}`],
      QTYS.map(n => btn(`${n}개`, `${canon(pq)} / ${n}`)));
  }
  if (ln.status !== '코팅 확인') return null;
  const G = QH.pickGroups(ln);
  if (!G.length || G.some(gr => gr.label !== '날수' && gr.label !== '코팅')) return null;
  const opts = ln.options.filter(o => o.status === 'OK' && o.price != null);
  if (!opts.length) return null;
  const pick = o => { const n = QH.nameParts(o.name), add = {};
    G.forEach(gr => { if (gr.idx === 0) add.blade = parseInt(n[0], 10); if (gr.idx === 5) add.coat = n[5].replace(/\s/g, ''); });
    return canon(Object.assign({}, pq, add)) + tail; };
  if (opts.length === 1 && !depth) return quote(pick(opts[0]), 1);  // 값 있는 후보가 하나뿐(예: 드릴은 2날만) — 바로 확정
  const P = opts.map(o => QH.nameParts(o.name));
  const diff = [0, 5].filter(i => new Set(P.map(x => x[i])).size > 1);
  const fixed = {};
  if (diff.indexOf(0) < 0) fixed.blade = parseInt(P[0][0], 10);
  if (diff.indexOf(5) < 0) fixed.coat = P[0][5].replace(/\s/g, '');
  const head = summary(Object.assign({}, pq, fixed), q);
  const rows = opts.map((o, i) => `${num(i)} ${diff.map(k => P[i][k]).join(' ')} ${won(o.price)}`);
  const miss = ln.options.length - opts.length;
  const txt = `${head} — ${opts.length}가지\n${rows.join('\n')}` + (miss ? `\n(그 밖 ${miss}가지는 정가표에 없음 — 담당자 확인)` : '')
    + `\n\n번호를 누르면 정해집니다.\n${FOOT}`;
  return reply([txt], opts.slice(0, 10).map((o, i) => btn(`${num(i)} ${diff.map(k => k === 5 ? (COAT_SHORT[P[i][5]] || P[i][5]) : P[i][k]).join(' ')}`, pick(o))));
}

function quote(text, depth) {
  const QH = globalThis.QuoteHelper;
  text = normQty(text);
  const all = String(text).split(/\r?\n/).filter(s => s.trim());
  if (all.length === 1) { const s1 = single(all[0], depth); if (s1) return s1; }
  const cut = all.length > MAX_READ ? all.length - MAX_READ : 0;   // CPU 한도(Workers 무료 10 ms) — 앞 40줄만 읽음
  const r = QH.quotePaste(cut ? all.slice(0, MAX_READ).join('\n') : text);
  const L = r.lines;
  if (!L.length) return reply(['읽을 줄이 없습니다.\n\n' + USAGE]);
  const cnt = {};
  L.forEach(l => { cnt[l.status] = (cnt[l.status] || 0) + 1; });
  const order = ['OK', '코팅 확인', '확인 필요', '정보 부족', '대상 아님'];
  const tally = order.filter(s => cnt[s]).map(s => `${s} ${cnt[s]}`).join(' · ');
  const total = r.total == null ? '합계 없음 — OK 줄이 없습니다' : `합계 ${won(r.total)}${r.complete ? '' : ' (일부 합계 — OK 줄만)'}`;
  const hint = L.length > 1 && cnt['코팅 확인'] ? '\n⚠ 줄은 그 줄만 따로 보내면 버튼으로 고를 수 있습니다.' : '';
  const okL = L.filter(l => l.status === 'OK' && l.price != null && l.qty != null && l.subtotal != null);
  const dTotal = DR && r.total != null && okL.length ? `\n${dTag()} 합계 ${won(okL.reduce((s, l) => s + dUnit(l.price) * l.qty, 0))}${r.complete ? '' : ' (OK 줄만)'}` : '';
  let first = `견적 ${L.length}줄 — ${tally}\n${total}${dTotal}${hint}\n\n${FOOT}${DFOOT()}`;
  if (first.length > FOLD) first = first.slice(0, FOLD);
  const parts = L.slice(0, MAX_LINES).map(lineText);
  const {bubbles, left} = pack(parts, 2);
  const rest = left + Math.max(0, L.length - MAX_LINES) + cut;
  if (rest > 0) bubbles[bubbles.length - 1] += `\n\n… 나머지 ${rest}줄은 견적 응답 도우미에서 확인해 주세요.`;
  return reply([first, ...bubbles]);
}

function customers(env) {
  const m = {};
  String(env.CUSTOMERS || '').split(';').forEach(p => {
    const i = p.indexOf('='); if (i < 1) return;
    const uid = p.slice(0, i).trim(), codes = p.slice(i + 1).split('|').map(s => s.trim()).filter(Boolean);
    if (uid && codes.length) m[uid] = codes;
  });
  return m;
}

const md = d => (d ? String(d).slice(5) : '');   // 2026-12-17 → 12-17
const kd = d => (d ? `${+String(d).slice(5, 7)}월 ${+String(d).slice(8, 10)}일` : '');   // 2026-12-17 → 12월 17일 (2026-12-14 「~경」 → 「~일」)
function shipLine(o) {
  let st;
  if (o.stage === '출고') st = `출고 ${md(o.out)}`;
  else if (o.ans) st = `${o.stage} · ${o.ans}`;   // 2026-12-16 공통 답 문장(scripts/regrind_answer.py → build_ship_json.py) — 생산팀 확인 건은 「확인 뒤 안내드리겠습니다.」
  else if (o.eta) st = `${o.stage} · 예상 ${kd(o.eta)}` + (o.late ? ` (늦으면 ${kd(o.late)})` : '');
  else st = `${o.stage} · 예상 어려움 — 생산팀 확인`;
  return `· ${o.so} (접수 ${md(o.date)})\n   ${st}`;
}
function shipReply(ship, list, title) {
  const head = `${title}\n자료 ${String(ship.made || '').replace(/^\d{4}-/, '')} 기준 · 참고값(지난 출고 기록으로 낸 예상 — 약속 날짜 아님)`;
  if (!list.length) return reply([head + '\n\n출고 전 수주가 없습니다.']);
  const open = list.filter(o => o.stage !== '출고');
  const done = list.filter(o => o.stage === '출고').sort((x, y) => String(y.out).localeCompare(String(x.out))).slice(0, 5);   // 최근 출고 5건만
  const parts = [...open, ...done].map(shipLine);
  const {bubbles, left} = pack(parts, 2);
  if (left > 0) bubbles[bubbles.length - 1] += `\n\n… 나머지 ${left}건은 담당자에게 문의해 주세요.`;
  return reply([`${head}\n출고 전 ${open.length}건` + (done.length ? ` · 최근 출고 ${done.length}건` : ''), ...bubbles]);
}
/* 2026-12-24 직원용 수주 1건 — 지연 일수와 할 일을 먼저, 고객에게 보낼 문장은 따로. 서버에 올린 칸만 씀(새 칸 없음) */
function staffDetail(ship, o) {
  const L = [o.nm || `거래처 ${o.code}`, `수주 ${o.so} · 접수 ${md(o.date)}`, ''];
  if (o.stage === '출고') L.push(`출고 끝 · ${md(o.out)}`);
  else {
    L.push(`단계: ${o.stage}`);
    if (o.dl > 0) L.push(`지연: ${o.dl}일(영업일)`);
    if (o.stage === '출고(일부)' && o.out) L.push(`일부 출고: ${md(o.out)}`);
    L.push(o.chk || !o.eta ? '예상 출고: 생산팀 확인 필요' : `예상 출고: ${kd(o.eta)}` + (o.late && o.late !== o.eta ? ` (늦으면 ${kd(o.late)})` : ''));
    if (o.ans) L.push('', `고객 답변용: ${o.ans}`);
  }
  return reply([`${L.join('\n')}\n\n${String(ship.made || '').replace(/^\d{4}-/, '')} 기준` + (o.stage === '출고' || o.chk || !o.eta ? '' : ' · 예상일은 참고값')]);
}
/* 거래처 이름 답 — 출고 전 모두(지연 먼저) + 최근 출고 5건 */
function nameReply(ship, names) {
  const mine = ship.orders.filter(o => names.includes(o.nm)), one = names.length === 1;
  const open = mine.filter(o => o.stage !== '출고').sort((a, b) => (b.dl || 0) - (a.dl || 0) || String(a.date).localeCompare(String(b.date)));
  const done = mine.filter(o => o.stage === '출고').sort(byText('out', -1)).slice(0, 5);
  const all = [...open, ...done], show = all.slice(0, PAGE), late = open.filter(o => o.dl > 0).length;
  const row = o => o.stage === '출고' ? `출고 ${md(o.out)}` : `${o.stage} · ` + (o.dl > 0 ? `지연 ${o.dl}일` : o.chk || !o.eta ? '생산팀 확인' : `예상 ${kd(o.eta)}`);
  const title = one ? names[0] : `거래처 ${names.length}곳`;
  const r = reply([`${title}\n출고 전 ${open.length}건` + (late ? ` (지연 ${late}건)` : '') + ` · 최근 출고 ${done.length}건` + (all.length > show.length ? `\n앞 ${show.length}건만 보입니다. 이름을 더 길게 보내 주세요.` : '')
    + `\n${String(ship.made || '').replace(/^\d{4}-/, '')} 기준`]);
  if (show.length) r.template.outputs.push(listCards({key: one ? '수주 목록' : '찾은 거래처', row, title: one ? o => `수주 ${o.so}` : null}, show));
  return r;
}
const NOT_READY = '출하예상일 답변은 2027년 1월(재연마 진행 현황 자동 추적 사용 시작)부터 열 예정입니다. 지금은 견적만 됩니다.';

/* ── 2026-12-24 C안 「현황판형」(decisions 2026-12-24 (1) · (2)) — 직원만 ─────────────────
 * 「현황」 = 여섯 가지 건수 + 버튼 · 「오늘 출하」 「지연」 등 = 목록 카드 20건씩(「지연 2」 = 다음 쪽). 상태는 서버에 두지 않음.
 * 자료에 거래처 이름(nm)이 있으면 이름을 먼저, 없으면 코드(2026-12-24). 이름은 이 직원용 목록에서만 쓴다.
 * 날짜는 한국 시간. 자료가 오늘 것이 아니면 「오늘」 건수는 0 이 아니라 「자료 없음」으로 — 0건과 헷갈리지 않게.
 * 출하 = 수주 전체가 출고 끝난 건(일부 출고는 미출하) · 지연 일수 = 영업일(as_tracker 규칙). 승인 거래처는 자기 수주 목록만(전체 건수 안 보임). */
const PAGE = 20;   // 2026-12-24 목록 카드(decisions 2026-12-24 (3)) — 카드 5장 × 4건
/* 목록 카드 — 거래처(이름 또는 코드)를 제목 칸에. 글자 크기 · 굵기 지정은 카카오 스킬 응답에 없음 [VEN-KAKAO-SKILL-GUIDE].
 * 한도(같은 문서): 카드 한 장 항목 5개 · 옆으로 넘기는 묶음(carousel) 안에서는 4개 · 묶음은 카드 5장 */
function listCards(k, rows) {
  const item = o => ({title: k.title ? k.title(o) : o.nm || `거래처 ${o.code}`, description: k.title ? k.row(o) : `${o.so} · ${k.row(o)}`, action: 'message', messageText: o.so});
  if (rows.length <= 5) return {listCard: {header: {title: k.key}, items: rows.map(item)}};
  const n = Math.ceil(rows.length / 4);
  return {carousel: {type: 'listCard', items: Array.from({length: n}, (_, i) => ({header: {title: `${k.key} (${i + 1}/${n})`}, items: rows.slice(i * 4, i * 4 + 4).map(item)}))}};
}
const kstDay = (now, add = 0) => new Date(now.getTime() + (9 + 24 * add) * 3600000).toISOString().slice(0, 10);
const byText = (k, dir = 1) => (a, b) => dir * String(a[k] || '').localeCompare(String(b[k] || '')) || String(a.so).localeCompare(String(b.so));
const KINDS = [
  {key: '오늘 출하', re: /^(오늘|금일)(출하|출고)/, need: 0, pick: (o, d) => o.stage === '출고' && o.out === d.today, sort: byText('date'), row: o => `접수 ${md(o.date)}`},
  {key: '어제 출하', re: /^(어제|전일)(출하|출고)/, need: 1, pick: (o, d) => o.stage === '출고' && o.out === d.yday, sort: byText('date'), row: o => `접수 ${md(o.date)}`},
  {key: '이번 주 출하', re: /^(이번주|금주)(출하|출고)/, need: 9, pick: (o, d) => o.stage === '출고' && o.out >= d.mon && o.out <= d.today, sort: byText('out', -1), row: o => `출고 ${md(o.out)}`},
  {key: '오늘 접수', re: /^(오늘|금일)(접수|수주)/, need: 0, pick: (o, d) => o.date === d.today, sort: byText('so'), row: o => o.stage},
  {key: '미출하', re: /^(미출하|미출고|출고전|출하전)/, need: 9, note: '접수 오래된 순', pick: o => o.stage !== '출고', sort: byText('date'), row: o => `접수 ${md(o.date)} · ${o.stage}`},
  {key: '지연', re: /^(납기)?지연/, need: 9, note: '오래된 순 · 영업일', pick: o => o.stage !== '출고' && o.dl > 0, sort: (a, b) => b.dl - a.dl || String(a.so).localeCompare(String(b.so)), row: o => `${o.dl}일 · ${o.stage}`},
];
const BOARD = KINDS.slice();
KINDS.push({key: '출하 예정', re: /^(오늘|금일|이번주|금주)?(출하|출고|납기)?(예상|예정)(일|일자)?|^납기(일|체크|확인|조회)*$/, need: 9, note: '날짜 빠른 순 · 참고값', pick: o => o.stage !== '출고' && !o.chk && o.eta, sort: byText('eta'), row: o => `${kd(o.eta)} · ${o.stage}`});
/* 질문 글 → {kind, page} 또는 null. 숫자(규격 · 수량)가 섞이거나 「예정 · 가능」을 묻는 글은 여기서 답하지 않음 */
function askOf(text) {
  if (/\n/.test(text) || text.length > 30) return null;
  const m = text.match(/^(.*?)\s+(\d{1,2})$/), body = (m ? m[1] : text).replace(/[\s?!.~]/g, '');
  if (/\d|가능/.test(body)) return null;
  if (/예정|예상/.test(body)) { const e = KINDS[KINDS.length - 1]; return e.re.test(body) ? {kind: e, page: m ? Math.max(1, Number(m[2])) : 1} : null; }
  if (/^(재연마)?(진행)?현황/.test(body)) return {kind: null, page: 1};
  const kind = KINDS.find(k => k.re.test(body));
  return kind ? {kind, page: m ? Math.max(1, Number(m[2])) : 1} : null;
}
function boardReply(ship, ask, now) {
  const today = kstDay(now), wd = new Date(today + 'T00:00:00Z').getUTCDay();
  const d = {today, yday: kstDay(now, -1), mon: kstDay(now, -((wd + 6) % 7))};
  const made = String(ship.made || ''), mday = made.slice(0, 10);
  const age = mday === today ? 0 : mday === d.yday ? 1 : 2;      // 0 오늘 자료 · 1 어제 자료 · 2 더 오래됨
  const listOf = k => (age > k.need ? null : ship.orders.filter(o => k.pick(o, d)).sort(k.sort));
  const stamp = `${made.replace(/^\d{4}-/, '')} 기준` + (age ? '\n⚠ 오늘 자료가 아직 올라오지 않았습니다.' : '');
  const btns = skip => BOARD.filter(k => k !== skip).map(k => { const L = listOf(k); return btn(L ? `${k.key} ${L.length}` : k.key, k.key); });
  if (!ask.kind) {
    const rows = BOARD.map(k => { const L = listOf(k); return `${k.key} ${L ? L.length + '건' : '— 자료 없음'}`; });
    return reply([`재연마 현황\n${rows.join('\n')}\n\n${stamp}`], btns(null));
  }
  const k = ask.kind, L = listOf(k);
  if (!L) return reply([`${k.key} — 자료 없음\n\n${stamp}`], [btn('현황', '현황'), ...btns(k)]);
  const pages = Math.max(1, Math.ceil(L.length / PAGE)), pg = Math.min(ask.page, pages);
  const rows = L.slice((pg - 1) * PAGE, pg * PAGE);
  const head = `${k.key} ${L.length}건` + (k.note && L.length ? ` (${k.note})` : '') + (pages > 1 ? ` — ${pg}/${pages}쪽` : '');
  const left = L.length - pg * PAGE;
  const more = left > 0 ? [btn(`다음 ${Math.min(PAGE, left)}건`, `${k.key} ${pg + 1}`)] : [];
  const r = reply([`${head}\n${stamp}` + (rows.length ? '\n항목을 누르면 자세히 나옵니다.' : '')], [...more, btn('현황', '현황'), ...btns(k)]);
  if (rows.length) r.template.outputs.push(listCards(k, rows));
  return r;
}

function handle(body, env = {}, ship = null, now = new Date()) {
  const ur = (body && body.userRequest) || {};
  const text = String(ur.utterance || '').trim();
  const uid = String((ur.user && ur.user.id) || '');
  const allowed = String(env.ALLOWED_USERS || '').split(',').map(s => s.trim()).filter(Boolean);
  const staff = !!uid && allowed.indexOf(uid) >= 0;
  const codes = staff ? null : (customers(env)[uid] || null);
  STAFF = staff;
  DR = staff ? rateOf(env) : null;   // 2026-12-18 할인가 — 직원만
  if (!staff && !codes) {
    return reply(['등록되지 않은 사용자입니다(사내 시험판).\n아래 번호를 관리자에게 보내 주세요.', uid || '(번호 없음)'], false);
  }
  if (!text || /^(사용법|도움말|help|\?)$/i.test(text)) return reply([staff ? USAGE_ST : USAGE]);
  if (/^견적$/.test(text)) return startMenu('');   // 2026-12-11 B안 — 예시 대신 형상 버튼
  const hasShip = ship && Array.isArray(ship.orders);
  if (staff && HOME_RE.test(text.replace(/[\s!.~]/g, ''))) return reply([HOME]);
  if (staff && hasShip && !/[\d\n]/.test(text) && text.length <= 40) {
    const nms = findNames(text, ship);
    if (nms.length) return nameReply(ship, nms);
  }
  const ask = askOf(text);                       // 2026-12-24 C안 — 현황 · 목록
  if (ask) {
    if (!ship || !Array.isArray(ship.orders)) return reply([NOT_READY]);
    if (staff) return boardReply(ship, ask, now);
    return shipReply(ship, ship.orders.filter(o => codes.indexOf(String(o.code)) >= 0), '출하예상일 — 보내 주신 제품');
  }
  const isShip = /^(출하예상일|출하)$/.test(text) || /^\d{10}$/.test(text) || /^출하\s+\S+/.test(text);
  if (isShip) {
    if (!ship || !Array.isArray(ship.orders)) return reply([NOT_READY]);
    const O = ship.orders;
    if (codes) {                                   // 승인 거래처 — 자기 코드 수주만
      const mine = O.filter(o => codes.indexOf(String(o.code)) >= 0);
      if (/^\d{10}$/.test(text)) {
        const one = mine.filter(o => o.so === text);
        return one.length ? shipReply(ship, one, '출하예상일') : reply(['그 수주번호는 찾을 수 없습니다. 「출하예상일」을 누르면 받은 수주 목록이 나옵니다.']);
      }
      return shipReply(ship, mine, '출하예상일 — 보내 주신 제품');
    }
    if (/^\d{10}$/.test(text)) {                   // 직원
      const one = O.filter(o => o.so === text);
      return one.length ? staffDetail(ship, one[0]) : reply(['그 수주번호는 자료에 없습니다(최근 출고 · 출고 전 수주만 있음).']);
    }
    const m = text.match(/^출하\s+(\d{6})$/);
    if (m) return shipReply(ship, O.filter(o => String(o.code) === m[1]), `출하예상일 — 거래처 코드 ${m[1]}`);
    return reply(['수주번호 10자리 또는 「출하 거래처코드(6자리)」로 보내 주세요.\n예) 2612080075 · 출하 104275']);
  }
  /* 직원이 규격이 하나도 없는 글을 보냄 → 견적으로 끌고 가지 않고 무엇을 할 수 있는지 안내(2026-12-24) */
  if (staff && hasShip && !/[\d\n]/.test(text)) {
    const q = globalThis.PriceLookup.parseQuery(text), w = nameWords(text);
    if (w.length || (!q.shape && !q.coat)) {
      const named = ship.orders.some(o => o.nm);
      return reply([w.length && named ? `「${w.join(' ').slice(0, 30)}」 거래처를 못 찾았습니다.\n출고 전 수주와 최근 30일 출고만 찾습니다. 이름 일부만 보내도 됩니다.` : `「${text.slice(0, 30)}」는 모르는 말입니다.\n${HOME}`]);
    }
  }
  return quote(text);
}

export { handle, USAGE, FOOT, customers, canon, rateOf };
