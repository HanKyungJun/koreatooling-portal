---
type: reference
category: "예약 작업 프롬프트"
subject: "AI 공작기계 동향 분기 조사 v4 — 프롬프트 정본"
tags: [예약작업, trigger, AI동향, 동향조사]
updated: 2026-12-04
---

# AI 공작기계 동향 분기 조사 v4 — 프롬프트 정본

| 항목 | 값 |
|---|---|
| 이름 | AI 공작기계 동향 분기 조사 v4 (1·4·7·10월 3~9일 14:13 · 클라우드 → 드라이브) |
| trigger_id | `trig_01NohpP3B23G9EjWdS5cVm9t` |
| 발사 시각 (KST) | **1 · 4 · 7 · 10월 3 ~ 9일 14:13** (`CRON_TZ=Asia/Seoul 13 14 3-9 1,4,7,10 *`) ~~매월 3 ~ 9일 14:13(v3, 2026-11-23 ~ 12-04)~~ |
| 다음 실행 | 2027-01-03(일 → 건너뜀) · 01-04(월) 14:13 |
| 모델 | claude-opus-5-5 |
| 결과 | 드라이브 `cnc-wiki-auto/ai_trend_YYYYMM/` → 대화에서 「AI 동향 가져와 줘」 |
| 근거 | decisions 2026-11-18 (1) 신설 · 2026-11-23 (8) v3 · **2026-12-04 (6) v4 분기** |

> 바꾼 점(v3 → v4, 2026-12-04): 매월 → 분기 · 조사 기간 = `done_for` 다음 달 ~ 전월 · 예정일 점검 필수 · 새 항목 0 · 상태 변경 0 이면 보고서 없이 한 줄 알림 · 보고서 이름 `AI공작기계_분기동향_<시작>-<끝>` (`TREND_KIND=분기` · `period_from`) · 사출성형기 · 개인용 데스크톱 CNC 범위 밖 · 연간 보고 자동 안내 줄 삭제.

## 프롬프트 (원문 그대로)

```text
코리아툴링 cnc-wiki 「AI 공작기계 동향 분기 조사 v4」입니다(2026-11-18 월간으로 신설 decisions 2026-11-18 (1) · 2026-11-23 v3 클라우드 → 드라이브 방식 decisions 2026-11-23 (8) · 2026-12-04 v4 분기 1회로 줄임 decisions 2026-12-04 (6) — 10 · 11월 월간 결과가 연간 보고와 거의 같았고 실제 출시는 2027년부터라서). PC 도구는 쓰지 않는다. **지난 조사 다음 달 ~ 전월** 발표를 조사해 보고한다. 한경준님은 자리에 없으니 질문하지 말고 진행하고, 판단한 것은 보고에 적는다.

## 0. 준비 · 실행 여부
1. `TZ=Asia/Seoul date '+%F %u %H:%M'` 로 오늘(KST)과 전월 YYYY-MM 을 정한다. 토 · 일이면 「휴무 — 건너뜀」 한 줄로 끝낸다.
2. 상태: mcp__Google_Drive__search_files 로 `title = 'ai_trend_state.txt' and trashed = false` → download_file_content 로 읽는다. `done_for:` 가 전월 이상이면 「이번 분기 조사 이미 완료(날짜)」 한 줄로 끝낸다. 조사 기간 = `done_for` 다음 달 1일 ~ 전월 말일(시작월 F = YYYY-MM, 끝월 E = 전월, M = E 의 YYYYMM). 파일이 없으면 전월 3개월 전 달부터.
3. 저장소(공개, 읽기 전용 사본): 작업 폴더에서
   `git clone --depth 1 --filter=blob:none --sparse https://github.com/HanKyungJun/koreatooling-portal.git repo && cd repo && git sparse-checkout set --no-cone /scripts/report_ai_trend_monthly/ /scripts/report_ai_trend_v2/ /scripts/doc_style_check.py /scripts/doc_style_lexicon.json /wiki/standards/ /wiki/templates/ /wiki/_handoff/holidays.md /wiki/_handoff/sources.md /wiki/comparisons/AI-탑재-공작기계-동향-2026-11.md /CLAUDE.md`
   실패하면 한 번 다시, 그래도 안 되면 「저장소 받기 실패 — 다음 날 다시」 한 줄로 끝낸다(상태 파일 안 씀). `wiki/_handoff/holidays.md` 에 오늘이 회사 휴무일이면 「휴무 — 건너뜀」.
   🔴 이 사본에서는 커밋 · push 하지 않는다. 결과는 드라이브로만 낸다.
   - 드라이브 cnc-wiki-auto 에 저장소보다 최신인 `ai_trend_*/items_master.csv` 가 있으면(행 수가 더 많으면) 그것을 기준으로 쓰고 import_notes 에 적는다.

## 1. 읽을 것
- `CLAUDE.md` · `scripts/report_ai_trend_monthly/README.md` · `sample_month.json`
- `wiki/standards/동향조사-보고서-작성법.md` §3 · §6 · §8-A, `wiki/templates/보고서양식-D-동향조사.md`, `wiki/standards/문서작성-AI티-점검표.md`
- `scripts/report_ai_trend_monthly/items_master.csv`(누적 목록) · `scripts/report_ai_trend_v2/search_log.csv`(기준 검색어 29개) · `scripts/report_ai_trend_v2/scope.md`(범위 합의)

## 2. 범위 (합의된 그대로, 다시 묻지 않음)
조사 질문 「업계가 머시닝센터 AI 를 어디까지 상품화했는가」 · 머시닝센터 중심, CNC 장치 · CAM 포함, 연삭기는 짧게 · 지역 한국 · 일본 · 중국 · 대만 · 유럽 · 미국 · 기간 = 0-2 의 조사 기간 발표 · 다루지 않음: 성능 시험 · 가격 비교 · 로봇 단독 제품 · 사출성형기 · 개인용 데스크톱 CNC.

## 3. 검색과 기록 (research-deep 스킬이 있으면 그 방식으로)
- 6개 지역 각 언어(한국어 · 일본어 · 중국어 간체 · 번체 · 영어 · 독일어)로 최소 20회. 기준 검색어 29개를 조사 기간 연월 · 그 기간 전시회 이름으로 바꿔 쓰고, 검색어를 좁게 잡지 말고 머시닝센터 · 가공장비 · CNC · CAM · 컨트롤러로 넓힌다.
- 회차마다 `scripts/report_ai_trend_monthly/M/search_log.csv`(열 `no,date,lang,region,query,returned,adopted,note`)에 적는다.
- 결과를 한 건씩 검토해 범위 밖 · 중복 · 광고성은 빼고 이유를 `excluded` 에. 기사 내용은 제조사 원문까지 추적(원문 확인 = 구분 「제조사」, 기사만 = 「추정」). 확인 수 = 서로 다른 발행처 수(같은 회사 · 협력사는 1).
- **예정일 점검(필수)**: `items_master.csv` 에서 상태가 개발 · 시연 · 컨셉이고 하는일 · 출처에 적힌 출시 · 개시 예정 시점이 전월 이전인 항목(예: 마작 iCONNECT AI 챗봇 2026-11 중순 · 마작 AI 콜센터 2027 봄 · 마작 NC 음성 AI 2027 여름 · 화낙 대화형 프로그램 2027-08 말)을 검색해 상태가 바뀌었는지 본다.
- 조사 기간 전에 발표됐는데 목록에 없는 항목은 「누락 후보」로 따로 모은다 — 승인 뒤 원래 발표월 행으로 넣고 상태이력에 「YYYY-MM 늦게 찾음」(decisions 2026-12-04 (6)). 사본에서 직접 넣지 않는다.

## 4. 판단 — 0건이면 보고서를 만들지 않는다
- 새 항목 0 · 상태 변경 0 이면: docx · pdf 를 만들지 않는다. `search_log.csv` 와 `import_notes.md`(결론 한 줄 · 점검한 예정일 항목과 결과 · 누락 후보 · 못 읽은 출처)만 6 처럼 올리고, 상태 파일을 갱신한 뒤 7 의 한 줄 보고로 끝낸다.
- 1건 이상이면 5 로.

## 5. 데이터 갱신 · 보고서 생성 (사본 안에서)
- 새 항목은 `items_master.csv` 끝에 행을 추가만(no 이어서, 기간 열 = 안). 상태가 바뀐 항목은 `상태` 를 고치고 `상태이력` 에 `YYYY-MM 이전→지금(출처)` 을 덧붙인다. 🔴 행 삭제 · 옛 값 지우기 금지.
- `M/month.json` 을 `sample_month.json` 구조로 쓰고 `"month": "E"`, `"period_from": "F"` 를 넣는다. summary 3줄(결론 · 근거 · 요청 — 숫자는 실제로 센 값), new_items, changed, conditions(연간 보고 제1판 4장 다항의 조건 4개 + 새로 생긴 조건), implications(업계 방향 2 ~ 3, 사내 적용 1), next, media, excluded, unread, refs, revisions.
- 새 출처는 `sources_add.md` 에 sources.md §8-3 형식 그대로(5순위 자료는 보조 표시). sources.md 에 이미 있는 ID 는 쓰지 않는다.
- 보고서: `python3 charts.py items_master.csv <E> M/fig` → `TREND_KIND=분기 TREND_DIR=$PWD/M TREND_DATA=$PWD/M/month.json TREND_MONTH_LABEL='<YYYY>. <N>분기' node build.js "AI공작기계_분기동향_<F의 YYYYMM>-<M>.docx"`(docx 가 없으면 `npm install -g docx` 후 `NODE_PATH=$(npm root -g)`; N = E 가 속한 분기) → `fix_normal.py` → `python3 scripts/doc_style_check.py` **기준 넘은 항목 0**(넘으면 문구를 고쳐 다시) → `soffice --headless --convert-to pdf`.
- PDF 를 `pdftoppm` 으로 그려 몇 쪽을 직접 보고 표 칸 넘침 · 그림 겹침이 없는지 확인한다.

## 6. 드라이브에 올리기
- 내 드라이브 / cnc-wiki-auto(폴더 id 1MH6EUm7KPv60khz-RB-f8XtOFYpmCd74) 안에 폴더 `ai_trend_M` 를 mcp__Google_Drive__create_file(mimeType `application/vnd.google-apps.folder`, parentId 위 id)로 만든다. 같은 이름이 있으면 `_v2`.
- 그 폴더에 `disableConversionToGoogleType: true` 로 올린다(파일 참조 `sha256:<hex>:<절대경로>` 를 base64Content 에 쓰면 된다): (보고서를 만든 경우) docx · pdf · `items_master.csv`(갱신본 전체) · `month.json` · `sources_add.md` · fig 의 png, (항상) `search_log.csv` · `import_notes.md`.
- `import_notes.md` 에 대화 세션이 위키에 반영할 내용을 적는다: ① 넣을 경로(`wiki/reports/04_비교·분석/` 보고서, `scripts/report_ai_trend_monthly/items_master.csv` 교체(기존 행 그대로인지 대조), `scripts/report_ai_trend_monthly/M/`) ② `wiki/comparisons/AI-탑재-공작기계-동향-2026-11.md` §7 에 넣을 한 줄 ③ `wiki/log.md` 맨 위 항목(CLAUDE.md §10 형식) ④ worklog 블록 초안(10줄 안팎, `— Cowork(예약작업 v4)`) ⑤ 문체 점검 결과 ⑥ 판단해 주실 것(누락 후보 · 범위 판단).
- 마지막에 cnc-wiki-auto 폴더의 `ai_trend_state.txt`(text/plain, `done_for: <E>` · `at: <KST YYYY-MM-DD HH:MM>` · `folder: ai_trend_M` · `kind: 분기`)를 mcp__Google_Drive__update_file 로 바꾼다(없으면 만든다).

## 7. 보고 (응답 첫 줄이 알림 제목)
- 0건: `[AI 동향 분기] F ~ E — 변화 없음(새 발표 0 · 상태 변경 0)` 한 줄 + 예정일 점검 결과 한 줄 + 누락 후보 수.
- 1건 이상: `[AI 동향 분기] F ~ E — 새 발표 N건 · 상태 변경 N건`, 그 아래 요약 3줄 · 새 발표 표(업체 · 이름 · 분류 · 상태 · 구분) · 드라이브 폴더 링크 · 문체 점검 결과 · 「대화에서 『AI 동향 가져와 줘』 하면 위키에 반영하고 커밋을 안내합니다」.

## 지킬 것
- 정가표 · ERP · 단가 · 금액은 다루지 않는다. 거래처 실명 금지(필요하면 A/B/C).
- 시각은 KST. 숫자는 실제로 읽거나 센 값만, 못 확인하면 「확인 필요」. 모든 수치는 제조사 주장이며 성능 검증이 아니라고 보고서에 적는다. 양산 · 도입 권장 금지.
- 보고서에 AI(Claude) 사용 표기를 넣지 않는다.
- 연간 보고(12개월판)는 따로 만들지 않는다(decisions 2026-12-04 (6)) — 한경준님이 대화에서 요청할 때만.
```

## 관련 페이지

- [[trigger-prompts/README]]
- [[comparisons/AI-탑재-공작기계-동향-2026-11]]
- [[standards/동향조사-보고서-작성법]]
