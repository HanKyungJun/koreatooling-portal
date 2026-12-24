/* 카톡 봇 사용 기록 (2026-12-24 Cowork — decisions 2026-12-24 (12))
 * 등록 직원(env.ALLOWED_USERS)이 한 번 물을 때마다 한 줄: 시각(한국) · 카톡 번호 · 메뉴 · 답을 찾았는지(1/0).
 * 남기지 않는 것: 보낸 글 내용 · 거래처 이름 · 수주번호 · 금액 · 직원 이름. 미등록자 · 승인 거래처는 기록하지 않음.
 * 저장소 = Cloudflare D1, 바인딩 이름 USE(setup_usage.py 가 만듦). 묶여 있지 않거나 저장이 실패해도 봇 답은 그대로 나간다.
 * 메뉴 이름은 봇 답의 첫 글로 가린다 — kakao_skill.js 의 답 문구를 바꾸면 test_usage_log.mjs 로 다시 확인. */
const firstText = out => { const o = ((out && out.template && out.template.outputs) || []).find(x => x.simpleText); return o ? String(o.simpleText.text) : ''; };

/* 보낸 글 + 봇 답 → [메뉴, 답 찾음 1/0]. 못 가리면 「기타」 */
export function classify(text, out) {
  const t = firstText(out), u = String(text || '').trim(), L1 = t.split('\n')[0], L2 = t.split('\n')[1] || '';
  const isNo = /^((영업|재연마|출하)\s*)?\d{10,11}$/.test(u);
  if (/^처리 중 오류/.test(t)) return ['오류', 0];
  if (/^(이렇게 물어보세요|재연마 견적 · 출하예상일 조회)/.test(t)) return ['사용법', 1];
  if (/^무엇을 찾으세요/.test(t)) return ['처음 화면', 1];
  if (/^내 카톡 번호/.test(t)) return ['내 번호', 1];
  if (/^그 (수주)?번호는/.test(t)) return ['번호 찾기', 0];
  if (/^출하예상일 답변은/.test(t)) return [isNo ? '번호 찾기' : '재연마', 0];
  if (isNo) return ['번호 찾기', 1];
  if (/^「.*」 거래처를 못 찾았습니다/.test(t)) return ['거래처 찾기', 0];
  if (/^「.*」는 모르는 말입니다/.test(t)) return ['모르는 말', 0];
  if (/^영업에서 「.*」 못 찾았습니다/.test(t)) return ['거래처 찾기', 0];
  if (/^(영업: 미출하|재연마: 미출하|출고 전|영업 최근 출하|재연마 최근 출고) ?\d/.test(L2)) return ['거래처 찾기', 1];
  if (/^(전체 현황|어느 쪽을 볼까요)/.test(t)) return ['현황', 1];
  const none = /자료 없음$/.test(L1) ? 0 : 1;
  if (/^영업 /.test(L1)) return ['영업', none];
  if (/^(재연마 |출하예상일|수주번호 10자리 또는)/.test(L1) || /^(오늘 출하|어제 출하|이번 주 출하|오늘 접수|미출하|지연|출하 예정) /.test(L1)) return ['재연마', none];
  const q = L1.match(/^견적 \d+줄 — (.*)$/);
  if (q) return ['견적', /(^| )OK \d|코팅 확인 \d/.test(q[1]) ? 1 : 0];
  if (/공구 규격을 못 읽었습니다|^읽을 줄이 없습니다/.test(t)) return ['견적', 0];
  if (/골라 주세요|번호를 누르면 정해집니다/.test(t)) return ['견적', 1];
  return ['기타', 1];
}

export const kstNow = now => new Date(now.getTime() + 9 * 3600000).toISOString().slice(0, 19).replace('T', ' ');

/* 저장할 한 줄 [시각, 카톡 번호, 메뉴, 찾음]. 직원이 아니면 null */
export function usageRow(body, out, env, now) {
  const ur = (body && body.userRequest) || {}, uid = String((ur.user && ur.user.id) || '');
  if (!uid || !String(env.ALLOWED_USERS || '').split(',').some(s => s.trim() === uid)) return null;
  return [kstNow(now), uid, ...classify(ur.utterance, out)];
}

/* 실패해도 던지지 않음 */
export async function logUse(body, out, env, now) {
  try {
    if (!env.USE) return false;
    const row = usageRow(body, out, env, now);
    if (!row) return false;
    await env.USE.prepare('INSERT INTO use_log (at, uid, menu, found) VALUES (?, ?, ?, ?)').bind(...row).run();
    return true;
  } catch (e) { return false; }
}
