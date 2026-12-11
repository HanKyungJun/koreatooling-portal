/* Cloudflare Workers 입구 — 빌드 때 정가 데이터 · 엔진이 앞에 붙는다(build_kakao_worker.py). 
 * 주소: https://<worker>/<SKILL_PATH> 만 받음(env.SKILL_PATH — 남이 주소를 몰라야 함). 그 밖 404. */
import { handle } from './kakao_skill.js';
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method !== 'POST' || !env.SKILL_PATH || url.pathname !== '/' + env.SKILL_PATH) return new Response('not found', {status: 404});
    let body;
    try { body = await request.json(); } catch (e) { return new Response('bad json', {status: 400}); }
    let out;
    let ship = null;                              // 출하 자료(KV 「SHIP」 키 orders) — 묶여 있지 않으면 null
    try { if (env.SHIP) ship = await env.SHIP.get('orders', 'json'); } catch (e) { ship = null; }
    try { out = handle(body, env, ship); }
    catch (e) { out = {version: '2.0', template: {outputs: [{simpleText: {text: '처리 중 오류가 났습니다. 잠시 뒤 다시 보내 주세요.'}}]}}; }
    return new Response(JSON.stringify(out), {headers: {'content-type': 'application/json; charset=utf-8'}});
  }
};
