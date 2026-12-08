# 현재 AI 인계

- 작업 ID: `shipment-order-decline-cause-2026-11-26`
- 상태: **Claude 조사 마침(2026-11-27 worklog #3 · 보고서 `wiki/reports/04_비교·분석/수주감소_원인분석_보고_20261127.docx`) — Codex 근거 대조 대기(카드 미작성)**
- 다음 담당: **Claude 사용 가능 시 조사·기록, 이후 Codex 근거 대조**
- 목적: 2026년 8월 수주 감소(7월 2,095개 → 8월 1,123개, -972개)의 사업상 배경을 내부 데이터에서 더 확인하고, 확인 불가한 원인은 가설로 분리한다.
- 시작 파일: `wiki/_handoff/수주감소_원인조사_Claude인계_20261126.md`

## Codex 준비 결과

- 기존 출하·수주 분석과 결정 기록을 대조해 확인 사실, 추정, 미확인 원인을 인계 파일에 정리했다.
- 핵심 구분: C 거래 종료(사유 미확인), O 10월까지 발주 공백(사유 미확인), 7월 출하 집중에 따른 시점 효과, 기타 거래처의 주기·물량 변동.
- 10월 수주 스냅샷의 공식 export 대조 및 수주 감소의 사업상 사유는 미확인이다.
- 거래처는 내부 익명 코드(A/B/C 등)로 표기한다. 실명은 인계 파일에 복사하지 않았다.

## Claude 요청 범위

- 인계 파일의 「Claude가 이어서 할 일」을 수행한다.
- 원본 분석 페이지는 사용자 추가 요청 전까지 수정하지 않는다.
- 검토 결과는 `ai-worklog-claude.md`에 Claude 본인 기록으로 추가한다. Codex는 Claude 전용 기록을 대신 작성하지 않는다.

## 별도 진행 상태

- 이전 작업 `handoff-2026-11-26-overview`의 Claude 검토는 보류 상태로 남아 있다. 본 인계가 우선 작업이며, overview 시험을 재개할지는 본 작업 뒤 판단한다.

## 대기 작업 카드 — codex-worklog-order-fix-2026-11-27

- 담당: Codex
- 상태: 마침 · 검산 통과(Claude 2026-11-27 — 첫 줄 `# Codex 작업 기록` · 인계 메모 블록 1개 · 블록 수 7)
- 목적: `ai-worklog-codex.md` 맨 앞(제목 위)에 붙은 「2026-11-26 — 수주 감소 원인 Claude 인계 메모」 블록을 제목 · 안내문 아래 첫 블록 자리로 옮긴다
- 읽을 파일: `wiki/_handoff/ai-worklog-codex.md` · `AGENTS.md` 「작업 종료 시」
- 할 일: 1. 블록 위치만 옮김(내용 수정 없음) 2. 파일 첫 줄이 `# Codex 작업 기록` 인지 확인
- 끝 기준: 첫 줄 = `# Codex 작업 기록`, 블록 수 변화 없음
- 결과 위치: `ai-worklog-codex.md` 에 3줄 기록 · 이 카드 상태 「마침」
- 하지 말 것: 다른 기록 내용 수정 · worklog.md 정리 · git commit

## 작업 카드 — erp-asis-usage-list-2026-11-30

- 담당: Codex
- 상태: 마침 · 검산 통과(Claude 2026-11-30 — 파일 35 = 표 35 · 합계 35 · 화면 코드 표본 4건 grep 일치 · 저장 호출 0) · **정정 1건**: 「TricoERP 탭」 시트가 erp_viewer.py 예시 쿼리 기준 — 실제 exe 원본은 erp_gui.py(TricoERP.spec) → 「TricoERP 탭(정정)」 시트 추가(원본 시트 · `_codex원본.xlsx` 보존)
- 목적: 통합 ERP 기능 범위를 정하기 위해 지금 사내 스크립트가 기존 ERP 에서 무엇을 읽는지 목록으로 만든다(decisions 2026-11-30 (1) · tasks 「2027 목표 — 3개 몰 + 통합 ERP」)
- 읽을 파일: `erp/` 폴더 .py 파일(목록) · `erp/erp_viewer.py` · `erp/erp_gui.py`
- 할 일: 1. 스크립트마다 [파일 · 하는 일 한 줄 · 읽는 ERP 화면 코드 / 메서드 · 업무 구분(수주 · 출하 · 생산 · 구매 · 재고 · 정가 · 품목 · 기타) · 쓰기(저장) 여부] 표 2. 뷰어(TricoERP) 탭 이름별로 같은 표 3. 업무 구분별 개수 합계
- 끝 기준: `erp/` 의 .py 전부가 표에 1줄씩(빠진 파일 0) · 합계 = 파일 수
- 결과 위치: `outputs/erp_asis/ERP_사용목록.xlsx` + `ai-worklog-codex.md` 3줄 · 이 카드 상태 「마침」
- 하지 말 것: 스크립트 실행 · ERP 서버 접속 · 토큰 / .env / json 계정 파일 열기 · 결과를 `wiki/`(공개 저장소)에 쓰기 · ERP 주소를 이 파일에 적기 · git commit

## 작업 카드 — erp-asis-master-scale-2026-11-30

- 담당: Codex
- 상태: 마침 · 검산 통과(Claude 2026-11-30 — 요약 A11 「창성 4,185 · 코고 7,356 · 코툴 7,526」 합 19,067 · C 시트 147행 · D 시트 2,231행 · 요약 F8 2,231 원본 재확인). 확인 불가 3항목(고유 품목 · 거래처 수 · 코드 규칙) 판단도 타당
- 목적: 새 ERP 가 감당할 기준 데이터 규모(품목 · 거래처 · 사업장 · 코드 체계)를 이미 받아 둔 자료에서 숫자로 낸다
- 읽을 파일: `outputs/price_lookup/ERP정가_점검_20261027.xlsx` · `erp/probe_code_master.py`(결과 파일 위치만 확인 → 그 결과 파일) · `wiki/erp/생산팀-업무분장-KPI체계.md`
- 할 일: 1. 품목 수(전체 · 사업장별 · 대분류별) · 같은 이름 다른 코드 · 정가 빈칸 수 2. 거래처 수(익명 코드 기준, 실명 쓰지 않음) · 사업장 이름과 수 3. 품목코드 자릿수 규칙과 한계(예: 직경 3자리) 요약
- 끝 기준: 숫자마다 출처 파일 · 시트 · 열이 붙어 있음(Claude 가 재검산할 수 있게)
- 결과 위치: `outputs/erp_asis/기준데이터_규모.md` + `ai-worklog-codex.md` 3줄 · 이 카드 상태 「마침」
- 하지 말 것: 단가 · 금액 옮겨 적기 · 거래처 실명 · ERP 서버 접속 · `wiki/` 에 쓰기 · git commit

## 작업 카드 — iso45001-work-application-2026-12-02

- 담당: Codex
- 상태: 마침 · 검산 통과(2026-12-07 Claude — 공식 자료 대조 합격 · PDCA 근거 1곳 정정 · DIS 링크 교체, 문서 §8) · 참고 자료로 마무리(사내 교육 결과 큰 문제 없음, 더 진행 안 함)
  - ~~마침 · 사용자 요청에 따라 초안 저장(Claude 현장 적합성 검토 대기)~~
- 목적: ISO 45001의 공식 요구 흐름을 CNC·MCT·공구연삭 등 사내 업무와 연결해 검토 초안으로 정리한다
- 읽을 파일: `wiki/reports/05_검증·노트/ISO_표준_참조집.md` · 사용자 제공 `AGENTS.md` · ISO 및 e나라 표준인증 공식 페이지
- 할 일: 적용 업무·조항 연결 · 현장 확인 전 예시임을 표시 · 판본/인증 주의사항과 공식 출처 기록
- 끝 기준: 근거 링크와 초안 상태가 명시된 검토 문서 저장
- 결과 위치: `wiki/reports/05_검증·노트/ISO45001_업무적용_검토_2026-12.md` · `ai-worklog-codex.md` 기록
- 하지 말 것: 인증 적합성 판정 · 현장 사실 단정 · 법률 자문 · 표준 전문 복사 · git commit

## 작업 카드 — code-card-test-ps1-parse-2026-12-08

- 담당: Claude Code
- 상태: 마침 · 검산 통과(2026-12-08 14:0x Cowork — 대상 11개 = find 대조 · BOM · 비ASCII 줄 11개 모두 표와 같음 · setup_scheduler.ps1 62 · 92행 한글 확인 · ps1 수정 0 · 카드 뒤 커밋 0. 카드의 「12개」는 Cowork 가 잘못 셈) · 마침 — 오류 0개 / 11 (2026-12-08 Code · 카드의 「12개」는 실제 11개 — scripts 10(하위 `anca-monitor\` 1 포함) + 바로가기 1)
- 목적: 코드 카드 넘기기(CLAUDE.md §0-E, 시험 중) 2차 실물 시험 — 코드 탭이 「코드 카드 진행해」 한 줄로 이 카드를 찾아 처리하는지 확인. 겸사로 12-04 이전 작업 때 못 한 ps1 문법 검사
- 읽을 파일: `CLAUDE.md` §0-E · 이 카드
- 할 일: 1) `scripts\*.ps1`(11개) · `바로가기\바탕화면_바로가기_생성.ps1`(1개)를 Windows PowerShell 5.1 의 `[System.Management.Automation.Language.Parser]::ParseFile` 로 검사(실행하지 말 것) 2) 파일별 오류 수 · BOM 유무 표 3) 이 카드 상태를 「마침 — 오류 n개 / 12」로 바꾸고 표를 카드 아래 「결과」에 붙임 4) `wiki/_handoff/worklog.md` 맨 위에 블록(§0-B, 「(Code)」 표시)
- 끝 기준: 12개 모두 결과가 있고 카드 상태 · worklog 블록이 바뀜
- 결과 위치: 이 카드 「결과」 · worklog.md
- 하지 말 것: ps1 실행 · 파일 수정(오류가 있어도 고치지 말고 보고만) · git add / commit · 예약 작업 변경

### 결과 (2026-12-08 Code)

검사: Windows PowerShell 5.1.19041 `[System.Management.Automation.Language.Parser]::ParseFile` — 실행 안 함 · 파일 수정 안 함. 대상은 `git ls-files "*.ps1"` 11개와 일치.

| 파일 | 오류 | BOM | 한글 등 비ASCII |
|---|---|---|---|
| scripts/delay_onboot_trigger.ps1 | 0 | 없음 | 없음 |
| scripts/hide_daily_task_window.ps1 | 0 | 없음 | 없음 |
| scripts/hide_onboot_task_window.ps1 | 0 | 없음 | 없음 |
| scripts/register_sales_monthly_task.ps1 | 0 | 없음 | 없음 |
| scripts/register_sales_weekly_task.ps1 | 0 | 없음 | 없음 |
| scripts/repath_scheduled_tasks.ps1 | 0 | 없음 | 없음 |
| scripts/setup_scheduler.ps1 | 0 | **없음** | **있음**(62행 · 92행) |
| scripts/setup_scheduler_v2.ps1 | 0 | 없음 | 없음 |
| scripts/test_step5_rc.ps1 | 0 | 없음 | 없음 |
| scripts/anca-monitor/run_scraper.ps1 | 0 | 있음 | 있음(주석 1 ~ 4행) |
| 바로가기/바탕화면_바로가기_생성.ps1 | 0 | 있음 | 있음 |

- ⚠️ 주의(보고만, 고치지 않음): `setup_scheduler.ps1` 은 BOM 없이 한글이 있다. PowerShell 5.1 은 BOM 없는 파일을 CP949 로 읽으므로 62행 문자열 `'_일일보고.xlsx'` 가 깨진 글자로 읽혀 `Test-Path` 가 늘 거짓 → 다시 만들기 분기가 매번 돌 수 있다(문법 오류는 아니라 ParseFile 에 안 잡힘). 지금 예약 작업(`Get-ScheduledTask` 읽기만)은 이 문자열을 쓰지 않는다 — CNC_Daily_Report · _OnBoot 은 `.vbs` 로 돈다. 그래서 지금 영향 없음, `setup_scheduler.ps1` 을 다시 돌려 등록할 때만 문제. 92행은 주석이라 영향 없음.

## 작업 카드 — as-tracker-auto-run-2026-12-08

- 담당: Claude Code
- 상태: 마침 · 검산 통과(2026-12-08 14:3x Cowork — 한경준님 `Start-ScheduledTask` 수동 실행 14:34:44 → 14:36:08 rc=0 · ERP 조회 1136번 · 79초 · 현황판 폴더 `regrind_progress.html` 저장 줄 · json 만든 시각 14:36 · 예상 출고 37 / 50. ✅ 15:07 정기 실행 15:07:01 → 15:09:57 rc=0 · 171초 · json 만든 시각 15:09 — 끝 기준 충족) · ⏸ 15:35 한경준님 지시로 예약 꺼 둠(`Disable-ScheduledTask`, 2027-01 사용 시작 때 `Enable-ScheduledTask`) · 15:07 정기 실행 확인(2026-12-08 15:10 Code — LastTaskResult 0 · 로그 15:07:01 → 15:09:57 rc=0 · 현황판 파일 15:09:56 · 만든 시각 15:09) → **끝 기준 충족**
- 목적: 3기 대표 과제 「재연마 진행 조회」를 사람 손 없이 돌게 — 평일 업무 시간에 1시간마다 ERP 실조회(읽기 전용) → 사내 현황판 폴더 `regrind_progress.html` 갱신. 지금은 `erp\as_tracker_share.bat` 를 눌러야만 바뀜
- 읽을 파일: `CLAUDE.md` §0-E · 이 카드 · `wiki/projects/Claude-3기/대표과제-재연마AS-진행추적.md` §5-A · §7 · `erp/as_tracker.py` 머리말(12-08 14:2x 예상 출고 추가) · 기존 예약 작업 숨김 방식(`scripts/hide_daily_task_window.ps1` · CNC_Daily_Report 의 `.vbs`)
- 할 일: 1) PC 에서 `python erp\as_tracker.py` 1회 — 출력의 ERP 조회 수 · 걸린 시간, `regrind_progress.html` 저장 줄, 화면에 「예상 출고」 열이 나오는지(지연 상위 5건 「예상 어려움 · 생산팀 확인」은 정상) 2) 실행 bat(`erp\as_tracker_auto.bat`, 출력은 `erp\snapshot\as_tracker_run.log` 에 덧붙임 — git 제외 폴더) + 예약 작업 `CNC_Regrind_Progress` 등록: 평일 09:07 부터 1시간 간격 17:07 까지 · 창 숨김(기존 작업과 같은 방식) · 다른 작업과 겹치면 기다림 3) 다음 정시 실행 1회 결과(`LastTaskResult` 0 · 로그 · html 만든 시각) 확인 → 이 카드 「결과」 + worklog 블록(「(Code)」)
- 끝 기준: 예약 실행 1회가 성공하고 현황판 폴더 `regrind_progress.html` 의 「만든 시각」이 그 실행 시각
- 결과 위치: 이 카드 「결과」 · worklog.md
- 하지 말 것: ERP 쓰기 · `as_tracker.py` 계산 규칙 변경 · 기존 예약 작업 변경 · `setup_scheduler.ps1` 실행 · 수정(BOM 문제) · git add / commit

### 결과 (2026-12-08 Cowork 검산)

- 등록: `CNC_Regrind_Progress` · 다음 실행 15:07:07(한경준님 `Get-ScheduledTaskInfo`) · 실행 `erp/run_as_tracker_hidden.vbs` → `erp/as_tracker_auto.bat` → 로그 `erp/snapshot/as_tracker_run.log`
- 수동 실행 결과: 수주 778 · 출고 전 50 · 지연 19 · 임박 8 · A/S 요청 102 · 연결 60 · rc=0
- 참고: 1회 ERP 조회 1136번(실적 날짜별 조회) — 1시간마다면 부담 없음. 10분 갱신(Netlify)으로 갈 때는 줄일 것

### 결과 (2026-12-08 Code)

1. PC 실조회 1회(14:2x, 손으로): ERP 조회 1,141번 · 89초(전체 97초) · 종료 코드 0 · `erp\snapshot\as_tracker.html` 저장 · 현황판 폴더 `regrind_progress.html` 저장 줄 나옴 · 화면에 「예상 출고」 열 있음 · 「예상 어려움」 5곳(지연 상위 — 정상). 집계: 수주 778 · 출고 전 50 · 지연 19 · 임박 8
2. 만든 파일(모두 `erp/` — git 제외 폴더, ASCII 만):
   - `erp\as_tracker_auto.bat` — `python erp\as_tracker.py`(--share 없음) · 출력은 `erp\snapshot\as_tracker_run.log` 에 덧붙임(시작 · 끝 시각 · rc 줄)
   - `erp\run_as_tracker_hidden.vbs` — 창 숨김 실행(`scripts\run_daily_report_hidden.vbs` 와 같은 방식, 0 = 숨김 · 끝날 때까지 기다림 · rc 돌려줌)
   - `erp\register_as_tracker_task.ps1` — 등록 스크립트(기본은 보기만, `-Apply` 로 등록 · 지우기는 머리말 한 줄). ParseFile 오류 0
3. 예약 작업 `CNC_Regrind_Progress` 등록: wscript.exe → vbs · 월 ~ 금 09:07 시작 · 1시간마다 · 8시간 5분 동안(마지막 17:07, 하루 9번) · 사용자 HAN Interactive Limited(CNC_Daily_Report 와 같음 — 로그인 중에만) · 겹치면 기다림(MultipleInstances Queue) · 30분 넘으면 멈춤 · PC 깨우지 않음
4. 정시 실행 확인: 15:07 실행 → `LastTaskResult` 0 · 로그 `start 15:07:01 … end 15:09:57 rc=0`(ERP 조회 1,136번 · 171초) · 현황판 폴더 `regrind_progress.html` 수정 시각 15:09:56 · 파일 안 만든 시각 「2026-12-08 15:09」 → **끝 기준 충족**. 다음 실행 16:07
- 로그 맨 위 14:34 실행(rc=0)은 한경준님 `Start-ScheduledTask` 수동 실행(위 Cowork 검산 줄)
- ⚠️ 겹침: 「다른 작업과 겹치면 기다림」은 작업 스케줄러에 다른 작업을 기다리는 설정이 없어 **같은 작업끼리만** 기다림(Queue)으로 함. 16:00 CNC_Daily_Report 와 16:07 이 겹칠 수 있음 — 둘 다 ERP 읽기만이라 막지는 않음. 문제 생기면 16:07 만 빼거나 시각을 옮김
- 하지 말 것 지킴: ERP 쓰기 0 · `as_tracker.py` 수정 0 · 기존 예약 작업 변경 0 · `setup_scheduler.ps1` 손대지 않음 · git add / commit 0

## 작업 카드 — tap-regrind-check-2026-12-08

- 담당: Claude Code
- 상태: 대기
- 목적: 3기 재연마 진행 조회에서 탭 재연마(외주)가 어떻게 보이는지 실제 ERP 로 센다. 한경준님 예시 = 수주 2611190197(품목코드 290-020944, 탭 재연마 — 「확인 가능하게 수정함」 16:17). 지금 화면은 품명 「재연마」 · 수량 359 · 작업수량 0 · 「접수 · 지연 7일」(12-08 15:09 자료)
- 읽을 파일: `CLAUDE.md` §0-E · 이 카드 · `wiki/projects/Claude-3기/대표과제-재연마AS-진행추적.md` §6-A · §7 · `erp/as_tracker.py` 머리말 · `wiki/erp/SF존-ERP-구조-분석.md` 라우팅 · 품목분류 줄(280 · 287행 근처)
- 할 일(모두 읽기 전용): 1) 2611190197 실조회 — 수주 품목 줄의 품목코드 · 품명 · 수량 · 출고, 한경준님이 고친 뒤 무엇이 보이는지(품목 이름 · 비고 등) 2) 최근 120일 재연마 수주 품목 줄에서 탭 재연마 찾기 — 품목코드 290- 와 그 품목 이름 · 품목분류 · 라우팅(외주 여부) 표, 290- 말고도 탭으로 보이는 코드가 있는지 3) 출고 전 50건 중 외주(라우팅 외주 포함) 품목이 든 수주 건수 · 그중 「지연」으로 잡힌 건수 4) 12-07 문의 거래처 B(전 측정 기록표 v2 「기록」 탭 12-07 14:00 줄의 거래처)의 탭 재연마 수주가 있는지(수주번호 · 단계) 5) 결과를 이 카드 「결과」에 표로 + worklog 블록(「(Code)」). 거래처명은 위키에 쓸 때 A/B/C
- 끝 기준: 2) 표와 3) 건수가 나옴 — 외주 건을 화면에서 어떻게 보일지(예: 「외주 중」 단계)는 Cowork 가 결과를 보고 추천 → 한경준님 승인
- 결과 위치: 이 카드 「결과」 · worklog.md
- 하지 말 것: ERP 쓰기 · `as_tracker.py` · `as_tracker_html.py` 수정 · 예약 작업 켜기(`CNC_Regrind_Progress` 는 2027-01 까지 꺼 둠) · git add / commit
