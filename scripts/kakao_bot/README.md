# 카톡 봇(재연마 견적) — 사내 시험판 (2026-12-11)

명세: `wiki/projects/Claude-3기/카톡봇-견적-출하예상-명세.md` · decisions 2026-12-11 (2)

| 파일 | 하는 일 |
|---|---|
| `kakao_skill.js` | 스킬 요청 → 응답(직원 명단 · 메뉴 · 견적 말풍선). 견적 판정은 `quote_helper_core.js` 그대로 |
| `worker_entry.js` | Cloudflare Workers 입구 — `POST /<SKILL_PATH>` 만 받음 |
| `build_kakao_worker.py` | 시범판 견적 응답 도우미 html 의 정가 데이터 + 엔진 + 스킬을 `outputs/kakao_bot/` 로 묶음(git 제외) |
| `test_kakao_skill.mjs` | 엔진 결과와 대조 · 말풍선 한도 · 명단 · 걸린 시간 |

## 시험

```
python scripts/kakao_bot/build_kakao_worker.py
node scripts/kakao_bot/test_kakao_skill.mjs
```

## 올리기(경준님 PC · 개인 Cloudflare 계정 — 1단계 견적만, 출하 자료 올리기 전에 회사 계정으로)

1. Cloudflare 가입(무료) → PowerShell 에서 `cd D:\cnc-wiki\outputs\kakao_bot` → `npx wrangler login`(브라우저 승인)
2. `npx wrangler secret put SKILL_PATH` — 아무도 모를 긴 영문 · 숫자(예: 32자). `npx wrangler secret put ALLOWED_USERS` — 처음엔 `x`(아무도 아님)
3. `npx wrangler deploy` → 나온 주소 `https://regrind-quote-bot.<계정>.workers.dev`
4. 챗봇 관리자센터 → 스킬 → 스킬 URL = `https://…workers.dev/<SKILL_PATH>` → 폴백 블록에 스킬 연결 · 응답 「스킬데이터 사용」 → 저장
5. 개발 채널에서 아무 말 → 「등록되지 않은 사용자」 + 번호 → 그 번호를 `ALLOWED_USERS` 에(쉼표로 여러 명) 다시 `secret put`
6. 정가표가 바뀌면: 견적 응답 도우미를 다시 만든 뒤 1번 빌드 · 시험 → `npx wrangler deploy`

⚠️ 주의: `SKILL_PATH` · `ALLOWED_USERS` 는 위키 · git 에 적지 않는다(Cloudflare 비밀 값에만).
