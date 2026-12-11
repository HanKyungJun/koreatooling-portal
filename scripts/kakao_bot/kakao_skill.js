/* 카톡 봇 스킬 응답 — 견적(공표 정가) · 출하예상일(준비 중) (2026-12-11 Cowork)
 * 명세: wiki/projects/Claude-3기/카톡봇-견적-출하예상-명세.md · decisions 2026-12-11 (2)
 * 견적 판정은 견적 응답 도우미와 같은 엔진(QuoteHelper.quotePaste) — 새 계산 없음. 정가만(할인율 · 거래처 단가 없음).
 * 입력: 오픈빌더 스킬 요청 JSON(userRequest.utterance · userRequest.user.id) → 출력: 스킬 응답 JSON(version 2.0).
 * 한도(카카오 스킬 가이드): 출력 1 ~ 3개 · simpleText 1,000자(500자 넘으면 접힘) · quickReplies 10개 이하 · 5초 안 응답.
 * 직원 명단: env.ALLOWED_USERS(쉼표로 나눈 user.id). 비어 있으면 아무에게도 견적을 답하지 않고 등록 안내만.
 * 2026-12-11 사람별 권한(decisions 2026-12-11 (5)): 직원 = 견적 + 출하 전체(수주번호 · 거래처 코드) /
 *   승인 거래처 = env.CUSTOMERS(「user.id=코드1|코드2;user.id=코드」) — 견적 + 자기 거래처 코드 수주만 / 그 밖 = 등록 안내만.
 *   출하 자료(ship) = worker_entry 가 KV(SHIP, 키 orders)에서 읽어 넘김 — build_ship_json.py 가 만든 최소 칸
 *   {made, orders:[{so, code, date, stage, eta, late, out}]}(거래처 이름 · 품목 · 수량 · 금액 없음). 없으면 「2027년 1월부터」 안내.
 */
const FOOT = '※ 공표 정가 기준 예상 금액(할인 적용 전 · 부가세 별도)이며 실제 견적은 담당자 확인 뒤 안내드립니다.';  // decisions 2026-12-10 (2)
const MAX = 1000, FOLD = 500, MAX_LINES = 30, MAX_READ = 40;
const QR = [['견적', '견적'], ['출하예상일', '출하예상일'], ['사용법', '사용법']]
  .map(([label, text]) => ({label, action: 'message', messageText: text}));
const CIRC = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳';
const won = n => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '원';
const num = (i) => i < CIRC.length ? CIRC[i] : `(${i + 1})`;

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

function reply(texts, quick = true) {
  const outputs = texts.filter(Boolean).slice(0, 3).map(t => ({simpleText: {text: t.length > MAX ? t.slice(0, MAX - 1) + '…' : t}}));
  const template = {outputs};
  if (quick) template.quickReplies = QR;
  return {version: '2.0', template};
}

function lineText(ln, i) {
  const q = ln.qty != null ? ` × ${ln.qty}` : '';
  const head = `${num(i)} ${ln.status === 'OK' ? '✔' : ln.status === '대상 아님' ? '✖' : '⚠'} ${String(ln.spec).trim()}${q}`;
  let body;
  if (ln.status === 'OK') {
    body = ln.subtotal != null ? `${ln.name} · 개당 ${won(ln.price)} = ${won(ln.subtotal)}` : `${ln.name} · 개당 ${won(ln.price)} (수량 확인 필요)`;
  } else if (ln.status === '코팅 확인') {
    const why = (globalThis.QuoteHelper.missingText(ln) || '코팅 종류 확인 필요');
    body = `${why} — 후보 ${ln.options.length}개`;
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

function quote(text) {
  const QH = globalThis.QuoteHelper;
  const all = String(text).split(/\r?\n/).filter(s => s.trim());
  const cut = all.length > MAX_READ ? all.length - MAX_READ : 0;   // CPU 한도(Workers 무료 10 ms) — 앞 40줄만 읽음
  const r = QH.quotePaste(cut ? all.slice(0, MAX_READ).join('\n') : text);
  const L = r.lines;
  if (!L.length) return reply(['읽을 줄이 없습니다.\n\n' + USAGE]);
  const cnt = {};
  L.forEach(l => { cnt[l.status] = (cnt[l.status] || 0) + 1; });
  const order = ['OK', '코팅 확인', '확인 필요', '정보 부족', '대상 아님'];
  const tally = order.filter(s => cnt[s]).map(s => `${s} ${cnt[s]}`).join(' · ');
  const total = r.total == null ? '합계 없음 — OK 줄이 없습니다' : `합계 ${won(r.total)}${r.complete ? '' : ' (일부 합계 — OK 줄만)'}`;
  let first = `견적 ${L.length}줄 — ${tally}\n${total}\n\n${FOOT}`;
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
function shipLine(o) {
  let st;
  if (o.stage === '출고') st = `출고 ${md(o.out)}`;
  else if (o.eta) st = `${o.stage} · 예상 ${md(o.eta)}경` + (o.late ? ` (늦으면 ${md(o.late)})` : '');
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
const NOT_READY = '출하예상일 답변은 2027년 1월(재연마 진행 현황 자동 추적 사용 시작)부터 열 예정입니다. 지금은 견적만 됩니다.';

function handle(body, env = {}, ship = null) {
  const ur = (body && body.userRequest) || {};
  const text = String(ur.utterance || '').trim();
  const uid = String((ur.user && ur.user.id) || '');
  const allowed = String(env.ALLOWED_USERS || '').split(',').map(s => s.trim()).filter(Boolean);
  const staff = !!uid && allowed.indexOf(uid) >= 0;
  const codes = staff ? null : (customers(env)[uid] || null);
  if (!staff && !codes) {
    return reply(['등록되지 않은 사용자입니다(사내 시험판).\n아래 번호를 관리자에게 보내 주세요.', uid || '(번호 없음)'], false);
  }
  if (!text || /^(사용법|도움말|help|\?)$/i.test(text)) return reply([USAGE]);
  if (/^견적$/.test(text)) return reply(['문의 내용을 줄마다 「규격 / 수량」으로 붙여 넣어 주세요.\n예) 평 4날 10파이 초경 코팅 / 5']);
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
      return one.length ? shipReply(ship, one, `출하예상일 — 거래처 코드 ${one[0].code}`) : reply(['그 수주번호는 자료에 없습니다(최근 출고 · 출고 전 수주만 있음).']);
    }
    const m = text.match(/^출하\s+(\d{6})$/);
    if (m) return shipReply(ship, O.filter(o => String(o.code) === m[1]), `출하예상일 — 거래처 코드 ${m[1]}`);
    return reply(['수주번호 10자리 또는 「출하 거래처코드(6자리)」로 보내 주세요.\n예) 2612080075 · 출하 104275']);
  }
  return quote(text);
}

export { handle, USAGE, FOOT, customers };
