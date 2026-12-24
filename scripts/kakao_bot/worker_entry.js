/* Cloudflare Workers 입구 — 빌드 때 정가 데이터 · 엔진이 앞에 붙는다(build_kakao_worker.py). 
 * 주소: https://<worker>/<SKILL_PATH> 만 받음(env.SKILL_PATH — 남이 주소를 몰라야 함). 그 밖 404. */
import { handle } from './kakao_skill.js';
import { logUse } from './usage_log.js';
/* KV 자료 — orders 출하(없으면 null) · sales 영업 수주(없으면 영업 메뉴 숨김) · items 작성자 · 품목코드(글자 그대로, 필요한 줄만 찾아 읽음).
 * 2026-12-24: 셋을 한꺼번에 읽고, 풀어 둔 자료를 1분 동안 다시 씀(연달아 누를 때 CPU 아낌). 하나라도 읽기에 실패하면 남겨 두지 않음 */
const KEEP_MS = 60000;
let kept = null;
async function load(env) {
  if (!env.SHIP) return {ship: null, sales: null, items: null};
  if (kept && Date.now() - kept.at < KEEP_MS) return kept.data;
  let bad = false;
  const get = (key, type) => env.SHIP.get(key, type).catch(() => { bad = true; return null; });
  const [ship, sales, items] = await Promise.all([get('orders', 'json'), get('sales', 'json'), get('items', 'text')]);
  const data = {ship, sales, items: sales ? items : null};
  kept = bad ? null : {at: Date.now(), data};
  return data;
}
export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (request.method !== 'POST' || !env.SKILL_PATH || url.pathname !== '/' + env.SKILL_PATH) return new Response('not found', {status: 404});
    let body;
    try { body = await request.json(); } catch (e) { return new Response('bad json', {status: 400}); }
    let out;
    const now = new Date(), {ship, sales, items} = await load(env);
    try { out = handle(body, env, ship, now, sales, items); }
    catch (e) { out = {version: '2.0', template: {outputs: [{simpleText: {text: '처리 중 오류가 났습니다. 잠시 뒤 다시 보내 주세요.'}}]}}; }
    if (ctx && ctx.waitUntil) ctx.waitUntil(logUse(body, out, env, now));   // 사용 기록은 답을 보낸 뒤에(2026-12-24 (12))
    return new Response(JSON.stringify(out), {headers: {'content-type': 'application/json; charset=utf-8'}});
  }
};
