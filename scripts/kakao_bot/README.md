# 카톡 봇(재연마 견적) — 사내 시험판 (2026-12-11)

명세: `wiki/projects/Claude-3기/카톡봇-견적-출하예상-명세.md` · decisions 2026-12-11 (2)

| 파일 | 하는 일 |
|---|---|
| `kakao_skill.js` | 스킬 요청 → 응답(직원 명단 · 메뉴 · 견적 말풍선). 견적 판정은 `quote_helper_core.js` 그대로 |
| `worker_entry.js` | Cloudflare Workers 입구 — `POST /<SKILL_PATH>` 만 받음 |
| `build_kakao_worker.py` | 시범판 견적 응답 도우미 html 의 정가 데이터 + 엔진 + 스킬을 `outputs/kakao_bot/` 로 묶음(git 제외) |
| `test_kakao_skill.mjs` | 엔진 결과와 대조 · 말풍선 한도 · 명단 · 사람별 권한 · 출하 · 걸린 시간 |
| `sync_users.py` | 엑셀 명단 `private_local/kakao_bot_명단.xlsx`(git 제외) → `ALLOWED_USERS` · `CUSTOMERS` 를 통째로 다시 올림(확인 화면 → y · `--dry-run` 확인만) |
| `build_ship_json.py` | `erp/snapshot/as_tracker.json` → `outputs/kakao_bot/ship.json`(수주번호 · 거래처 코드 · 단계 · 예상일 · 답 문장 `ans` · 생산팀 확인 `chk`만). 답 문장은 공통 파일 `scripts/regrind_answer.py`(2026-12-16, decisions 2026-12-16 (1)) — 진행 조회 화면 · TricoERP 뷰어와 같은 문장 |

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
5. 개발 채널에서 아무 말 → 「등록되지 않은 사용자」 + 번호 → 엑셀 명단에 한 줄 추가 → `python scripts\kakao_bot\sync_users.py`(2026-12-11~ — 손으로 `secret put` 하지 않음)
6. 정가표가 바뀌면: 견적 응답 도우미를 다시 만든 뒤 1번 빌드 · 시험 → `npx wrangler deploy`

⚠️ 주의: `SKILL_PATH` · `ALLOWED_USERS` · `DISCOUNT_RATE` 는 위키 · git 에 적지 않는다(Cloudflare 비밀 값에만).

## 직원 할인가 한 줄 (2026-12-18 — decisions 2026-12-18 (2))

- `npx.cmd wrangler secret put DISCOUNT_RATE` — 값은 `0.xx` 꼴 0 과 1 사이 소수(대외비 — 실제 값은 여기 적지 않음). 넣으면 **직원에게만** 견적 줄 · 합계 · 수량 고르기 화면에 「할인 ×율 개당 … = …」 한 줄이 더 나온다
- 개당 = 정가 × 율 **10원 올림**(ROUNDUP(정가×할인율, -1)) · 소계 = 할인 개당 × 수량. 승인 거래처 · 명단 밖에는 안 보임. 값이 없거나 잘못되면 지금처럼 정가만
- 끄기: `npx.cmd wrangler secret delete DISCOUNT_RATE`

## 현황 · 목록 — C안 (2026-12-24 — decisions 2026-12-24 (1) · (2))

- 직원만: 「현황」 = 오늘 · 어제 · 이번 주 출하 · 오늘 접수 · 미출하 · 지연 건수 + 버튼 6개 / 「지연」 등 = 목록 카드(2026-12-24 (3)) 20건씩 — 거래처가 제목, 5건 넘으면 옆으로 넘김(4건 × 5장), 누르면 그 수주 출하 답변. 「지연 2」 = 다음 쪽
- 거래처 이름: `build_ship_json.py --names` → `ship_names.json`(따로). 기본 자료 `ship.json` 에는 없음 — 내부 시험은 이름 자료를 올림(decisions 2026-12-24 (4)): `npx.cmd wrangler kv key put --binding SHIP orders --path ship_names.json --remote`
- 거래처 이름(일부도 됨, 「○○기공 납기 체크」) → 그 거래처 수주 · 「출하 예정 · 출하예상」 → 예상일 빠른 순 · 「처음으로 · 취소 · 초기화 · 메뉴」 → 처음 화면. 규격이 없는 모르는 말은 견적으로 보내지 않고 안내(2026-12-24)
- 출하 = 수주 전체가 출고 끝난 건수(일부 출고는 미출하) · 미출하 · 지연 = 최근 120일(출하 보류 · 정리 필요 제외) · 지연 일수 = 영업일
- 자료가 오늘 것이 아니면 「오늘」 건수는 「자료 없음」. `ship.json` 에 `dl`(지연 영업일) 칸 추가
- 시험 기간에는 기존 개인 계정 KV 를 씀(아래 「회사 계정으로 옮긴 뒤」는 업무 사용 전 조건으로 유지). `build_kakao_worker.py` 는 `wrangler.toml` 의 `[[kv_namespaces]]` 를 남긴다

## 영업 수주 (2026-12-24 — decisions 2026-12-24 (5))

- 자료: `python erp\\sales_orders.py` → `erp/snapshot/sales_orders.json`(KV 키 `sales`). 올리기: `npx.cmd wrangler kv key put --binding SHIP sales --path ..\..\erp\snapshot\sales_orders.json --remote`(outputs\kakao_bot 에서). 이 키가 없으면 봇은 영업 메뉴를 숨기고 재연마만 답함
- 처음 화면 = 영업 · 재연마 · 현황 · 견적 · 사용법 · 취소. 이름 · 수주번호는 양쪽을 함께 찾음. 버튼 줄 맨 끝은 늘 「취소」
- 출하 전표(2026-12-24 (8)): `ships` = 최근 7일 [출하번호 · 수주번호 · 출하일자 · 창고 · 운송방법 · 수량 · 직송]. 「영업 오늘 출하 택배」처럼 골라 보기 · 출하번호 11자리 찾기. 화면 합계 대조는 `--check`
- 자동 올리기(2026-12-24 (11)): 예약 `CNC_Kakao_Upload` 매일(토 · 일 · 휴무 포함, 2026-12-30~) 08:12 ~ 18:12 30분마다 → `erp\kakao_upload.py`(바뀐 것만 · 기록 `erp\snapshot\kakao_upload.log`). 등록 `erp\register_kakao_upload_task.ps1 -Apply`(꺼진 상태) · 켜기 `Enable-ScheduledTask -TaskName CNC_Kakao_Upload`
- 작성자 · 품목코드(2026-12-24 (10)): `erp/snapshot/sales_items.txt` → KV 키 `items`(`--path ..\..\erp\snapshot\sales_items.txt`). 없으면 그 줄만 안 나옴
- 영업 메뉴(2026-12-24 (9)): 「영업」 → 수주 · 출하 먼저 → 수주(미출하 · 일주일 넘음 · 오늘 수주) / 출하(오늘 · 어제 출하 · 납품 예정)
- 영업 목록: 미출하(2026-12-24 「안 나감」에서 바꿈 — 일부만 나간 주문도 포함) · 일주일 넘음(납기 칸은 수주일과 같게 자동 입력돼 안 씀) · 오늘 수주 · 오늘 출하 · 어제 출하 · 납품 예정(납품일자가 오늘 뒤 — 뜻은 확인 필요)

## 사용 기록 (2026-12-24 — decisions 2026-12-24 (12)) — ⏸ 보류(코드만 있음)

- 저장소를 만들기 전에는 봇을 다시 올려도 기록되지 않는다

- 남기는 것: 시각 · 카톡 번호 · 메뉴 · 답을 찾았는지(직원만). 보낸 글 · 거래처 이름 · 수주번호 · 금액 · 직원 이름은 안 남김. 저장이 실패해도 답은 나감
- 처음 한 번: `python scripts\kakao_bot\setup_usage.py`(저장소 D1 `kakao-bot-usage` 만들기 · `wrangler.toml` 연결 · 표 만들기) → `npx.cmd wrangler deploy`
- 보기: `private_local\카톡봇_사용량.bat` 두 번 누르기(= `usage_report.py`) → 사람별 · 날짜별 · 메뉴별 표와 `private_local\카톡봇_사용량.xlsx`
- 메뉴는 봇 답의 첫 글로 가린다 — `kakao_skill.js` 의 답 문구를 바꾸면 `node scripts/kakao_bot/test_usage_log.mjs` 로 「기타」가 안 생기는지 확인
- KV 자료 3개는 한꺼번에 읽고 1분 동안 다시 쓴다(자료를 올린 뒤 반영이 최대 1분 늦을 수 있음)

## 사람별 권한 · 출하(2026-12-11 — decisions 2026-12-11 (5), 2027-01 사용 시작 때)

- 직원: `ALLOWED_USERS`(쉼표) — 견적 + 출하 전체(수주번호 10자리 · 「출하 거래처코드」)
- 승인 거래처: `npx.cmd wrangler secret put CUSTOMERS` — 값 `번호=거래처코드;번호=코드1|코드2` · **영업이 실제 그 거래처 사람인지 확인한 뒤에만 등록**. 「출하예상일」을 누르면 그 코드 수주만(남의 수주번호를 넣어도 「찾을 수 없습니다」)
- 출하 자료: 회사 계정으로 옮긴 뒤 KV 만들기 `npx.cmd wrangler kv namespace create SHIP` → 나온 id 를 `wrangler.toml` 에 `[[kv_namespaces]] binding = "SHIP" id = "…"` → `python scripts/kakao_bot/build_ship_json.py` → `npx.cmd wrangler kv key put --binding SHIP orders --path ship.json --remote`(as_tracker 정기 실행 뒤마다)
- 거래처 이름은 서버에 올리지 않는다 — 화면에도 거래처 코드 · 수주번호만
