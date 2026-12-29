---
type: cadcam
tags: [ANCA, ToolRoom, iGrind, MCP, Claude, 공구파일, tom, 휠팩, wpk, 자동화]
sources:
  - "[VEN-ANTHROPIC-CONNECTOR-UNLISTED]"
  - "[VEN-MCP-LOCAL-SERVERS]"
  - "[VEN-ANCA-CIM3D-UM2014]"
updated: 2026-12-29
---

# ANCA ToolRoom – Claude 연동 (로컬 MCP)

> 요약: 컴퓨터2 의 ANCA ToolRoom 공구 파일(.tom) · 휠팩(.wpk)을 Claude 가 읽어 요약 · 비교하고, 시험용 새 공구 파일을 만든다. 연동 서버는 Claude 설정 파일에 등록해 쓴다. **생성한 공구 파일은 시험용 — 양산 적용 전 테스트 → 측정 → 검증 필수.** 근거: decisions 2026-11-23 (3) ~ (6).

⚠️ 주의: 사내 ToolRoom 공구 라이브러리(.tom)는 검증된 조건 모음이 아니다. 공구 요약 · 비교 · 파라미터 조회 결과를 가공 · 연삭 조건의 근거로 인용하지 않는다.

## 1. 구성 (2026-11-23 동작 확인)

| 항목 | 값 | 신뢰도 |
|------|-----|--------|
| 설치 PC | 컴퓨터2 (ToolRoom 설치 PC, cnc-wiki 없음) | 실측 검증 |
| 연동 서버 | `Claude outputs\ToolRoom연동\server\node.exe` + `index.js`, 서버 이름 `anca-toolroom`, v0.3.0(11-23) → v0.5.2(12-15) → v0.5.4(2026-12-16) → v0.5.5(2026-12-22) → v0.5.6(2026-12-28) → **v0.5.8(2026-12-29)** | 실측 검증 (컴퓨터2 Cowork · 챗 — v0.5.4 실제 실행 12-16 11:00 · v0.5.5 실제 실행 12-22 15:30 ~ 15:31) |
| 설치 위치 | `E:\Program Files (x86)\ANCA\RN32.1-1\Claude outputs\ToolRoom연동\` (안내: `설치_및_사용_안내.md` §10 ~ 12-2) · 시험 공구 `…\RN32.1-1\toolroom\user\tools\_Claude\` (P: 연결 드라이브 기준 `P:\toolroom\…`) | 실측 검증 (2026-12-14 인계) |
| CIM3D 설치 위치 | `C:\Program Files (x86)\ANCA\CIMulator3D\`(ToolRoom 폴더와 별도) · 설명서 `Documentation\UserManual\cim3d_en.pdf` = *CIMulator3D 2014 User Manual*(120쪽, 2018-11-15) [VEN-ANCA-CIM3D-UM2014] | 실측 검증 (2026-12-16 컴퓨터2) |
| 등록 방식 | `claude_desktop_config.json`(Windows 기본 위치 `%APPDATA%\Claude\`)의 `mcpServers` 에 등록 | 제조사 기준 [VEN-MCP-LOCAL-SERVERS] |
| 인식 결과 | 공구 183개 · 휠팩 36개 | 실측 검증 |
| ToolRoom 빌드 | 9.22 patch 60.15 / Build 682 | 실측 검증 — RN 표기와의 관계는 §7 |
| 예비 | `.mcpb` 확장 파일 — 회사 계정에서 확장 설치가 허용될 때만 | decisions 2026-11-23 (6) |

## 2. 왜 설정 파일 등록인가 ★★★

- 회사 계정은 데스크톱 확장 설치 메뉴가 꺼져 있다 — 설정에 「확장 프로그램」이 없고 「커스텀 커넥터 추가」가 비활성(2026-11-23 컴퓨터2 확인).
- Claude 공식 문서: 조직이 확장을 끄면 설정에 Extensions 가 나타나지 않는다(*When extensions are turned off, Extensions doesn't appear in settings*) [VEN-ANTHROPIC-CONNECTOR-UNLISTED] — 제조사 기준.
- 그래서 확장(.mcpb) 대신 로컬 MCP 서버를 설정 파일에 직접 등록했다 [VEN-MCP-LOCAL-SERVERS].

## 3. 기능 (v0.3.0 → v0.5.8)

| 기능 | 내용 | 비고 |
|------|------|------|
| 공구 요약 · 비교 · 파라미터 조회 | .tom 파일 읽기 | ToolRoom 원본은 읽기만 |
| 휠 원주속도 점검 | 휠 지름 · RPM 으로 Vc 계산 | 기준은 [[tools/wheels/index]] 「원주속도 기준」 |
| ToolRoom 화면 보기 | 캡처만(조작 없음) | |
| 새 공구 파일 만들기 | 기존 공구를 바탕으로 값 일부 변경 | 규칙 §5 · 못 바꾸는 값 있음 |
| CIM3D 보기 조작 (v0.4.0, 12-14) | CIM3D(CIMulator3D) 창 안에서만 마우스 회전 · 이동 · 확대 · 클릭 | 제목 줄 · 다른 창 · 키보드 막음. iGrind 는 보기만 |
| 정해진 화면 동작 (v0.5.x, 12-15) | iGrind: `_Claude` 의 .tom 열기 · 시뮬레이션 완료 대기 · 「CIM 3D」 버튼 / CIM3D: Display · Analyse 메뉴만, 「Sectioning Plane」 숫자 입력 · 버튼(Save/Load steps 제외) | 저장 · 값 수정 · 다른 버튼 · File/Grind/Machine 메뉴 막음 · v0.5.1 ~ v0.5.2 는 하위 메뉴를 못 읽어 메뉴 실행이 실제로는 안 됐음(→ v0.5.3) |
| CIM3D 메뉴 번호 실행 (v0.5.3, 12-16) | 메뉴를 펼쳐 이름을 찾는 대신 `Cimulator3D.exe` 메뉴 표(MENU 130, 135개 항목)에서 읽은 번호를 창에 보냄(WM_COMMAND) | 허용 범위는 12-15 그대로(Display · Analyse). 회색 항목은 보내도 실행 안 됨 — decisions 2026-12-16 (2) |
| Window 화면 전환 · Cycle Time (v0.5.4, 12-16) | Window 메뉴 화면 전환 6개(3D · Measurement · Cross-Section · 3D Projections · 2D · Status) · Cycle Time 창 「Calculate air time」 버튼 | Network Information · License · Reset Window Layout, Cycle Time 창 다른 버튼 · 숫자 입력 막음 — decisions 2026-12-16 (3) |
| 충돌 검사 · 최소 돌출 · 1차 여유각 (v0.5.5, 12-22) | 「Collisions」 창 「Check collisions」 버튼 · 「Minimum Protrusion」 창 「Calculate」 버튼 누르기 · 새 파일의 외경 1차 여유각(`od_pri_fn`) 변경 | 두 창의 숫자 입력(Safety gap 등) · 다른 버튼 막음. 여유각은 단일값을 쓰는 파일만 · 0 초과 30° 이하 — decisions 2026-12-22 (12) |
| 확인 창 처리 `toolroom_igrind_prompt` (v0.5.6, 12-28) | 휠팩 장착(Pack 1) · 저장 안 함(No) · 메모 · 경고 확인(OK) · 시뮬레이션 생성 취소(Cancel)만 누름 | **저장(예)은 누를 수 없음** — decisions 2026-12-28 (6) |
| 제목 없는 「Warning」 창 처리 (v0.5.8, 12-29) | iGrind 의 제목 없는 「Warning」 창을 읽고 OK 로 닫음 | 저장(예) · 휠 측정 경고창 · Error 창은 누르지 않음. 컴퓨터2 에서 08:45 · 08:55 확인 — decisions 2026-12-29 (2) |

> 🔴 **보안 정정 (2026-12-15)** — CIM3D 메뉴 줄은 창 안쪽에 그려지는 메뉴라 v0.4.0 의 「메뉴 줄 막음」은 실제로 막지 못했다(사용한 적은 없음). v0.5.1 부터 화면 조작 도구가 메뉴 줄(작업 영역 맨 위 24 px)을 클릭하지 못하게 막았다 — decisions 2026-12-15 (1).

⚠️ 경고: 휠 원주속도 점검에서 Vc > 30 m/s 가 나오면 레진 본드 한계를 넘을 수 있다 — 휠 제조사 최고 사용 속도부터 확인한다.

### 3-1. CIM3D 쓸 만한 메뉴 (설명서 — 2026-12-16 컴퓨터2 열람)

| 메뉴 | 하는 일 | 근거 |
|---|---|---|
| Analyse → Cycle Time | 오퍼레이션별 접촉 시간(Contact) · 공중 이동(Air = Rapid + Gap) 분리. 「Calculate air time」을 눌러야 Air 가 채워짐 — 연삭 시간 단축 검토용(사례: [[projects/D6-평엔드밀-T시리즈-시뮬레이션]] §3-1) | 제조사 기준 [VEN-ANCA-CIM3D-UM2014] 7.2 · 11.4.3 |
| Analyse → Collisions | 휠 · 공구 · 장비 충돌 검사 | 제조사 기준 [VEN-ANCA-CIM3D-UM2014] 7.3 · 11.4.4 |
| Analyse → Minimum Protrusion | 휠과 콜릿이 닿지 않는 최소 돌출 길이 계산(안전 거리 포함). 충돌 검사를 통과해도 틈이 작을 수 있어 함께 본다(사례: [[projects/D6-평엔드밀-T시리즈-시뮬레이션]] §4-7) | 제조사 기준 [VEN-ANCA-CIM3D-UM2014] 7.6 |
| Window → Cross-Section | 단면 화면. ~~Analyse 메뉴~~ → **Window 메뉴**(2026-12-16 정정) | 제조사 기준 [VEN-ANCA-CIM3D-UM2014] 11.1.6 |
| Cross-Section 측정 표 | **Alt 키를 누른 채** 표면 위로 프로브를 옮기고, 클릭 · 끌기로 거리 측정 — 12-14 「클릭만으로 측정 표가 안 채워짐」의 이유 | 제조사 기준 [VEN-ANCA-CIM3D-UM2014] 11.3.3 |

- ⚠️ 주의: 사이클 타임은 예상값이며 실제와 약간 차이가 있다고 설명서에 적혀 있다 — 실제 시간은 장비에서 잰다.
- 설명서 쪽 번호 · 문장은 컴퓨터2 열람 전달 — 컴퓨터1 사본 없음(원문 대조 `확인 필요`, §7).

## 4. 휠 번호 읽는 법 ★★★ (실측 검증)

| 구분 | 순서 |
|------|------|
| 휠팩(.wpk) 파일 안 나열 | 스핀들 쪽부터 |
| ToolRoom · iGrind 화면 번호 | **아버 끝(스핀들에서 먼 쪽)부터 1번** — 파일 순서의 역순 |
| 화면 표기 예 | `w3 p1` = 3번 휠 · 1번 팩 |

- 계기: 현장 지적 — 4F CO 의 「7. Endface Gash」 · 「9. OD Corner End Finishing」 휠이 반대로 나옴(v0.1.0).
- 대조: 사내 공구 파일 41개의 뒷면(back) 사용 70건 — 파일 순서로 번호를 매기면 49건이 뒷면 연삭면이 없는 11V9 휠(`Qualify_Back = false`)에 걸리고, 역순이면 0건. 역순 번호가 iGrind 화면의 9개 오퍼레이션 휠 · 팩 번호와 일치.
- v0.1.0 의 휠 대응 결과는 폐기, v0.1.1 부터 수정(decisions 2026-11-23 (5)).

## 5. 공구 파일 만들기 규칙

### 5-1. 저장 위치 (decisions 2026-11-23 (3))

- 새 공구 파일은 `toolroom\user\tools\_Claude\` 에만 저장한다. 같은 이름이 있으면 만들지 않는다(덮어쓰기 없음).
- ToolRoom 원본 공구 파일은 읽기만 한다.
- 이 폴더를 고른 이유: 경로가 짧고(P: 기준 약 41 byte) 사내 공구 라이브러리와 섞이지 않음.

### 5-2. 전체 경로 100 byte 이하 (decisions 2026-11-23 (4)) ★★★

- 증상: iGrind 경고 「PPI Execution Error — p:/3dx/tmp/sim/igrind1/map1/map1.pp line 182, String too long to fit into variable」 → Invalid Tool.
- 원인: iGrind 가 만드는 내부 프로그램에서 `tom_filename` 에 .tom 전체 경로를 넣다가 길이 초과.

| 전체 경로 길이 | 결과 | 신뢰도 |
|------|------|------|
| 64 byte (106 byte 와 같은 내용) | 정상 | 실측 검증 |
| 99 · 100 byte | 정상 | 실측 검증 |
| 106 byte | Invalid Tool | 실측 검증 |

- 한글 1자 = 2 byte 로 센다. 영문 이름 + 짧은 폴더를 쓰고, 100 byte 를 넘으면 만들지 않는다. 사람이 저장할 때도 깊은 한글 폴더 · 긴 파일명은 피한다.
- 정확한 한계는 100 ~ 105 byte 사이로 미확정 → 100 byte 로 보수 적용.

### 5-3. 생성 기능으로 못 바꾸는 값 (2026-11-23 기준)

- 0(ZERO) 저장값 · 함수형 값 · 선택형 값.
- 예외(v0.5.5, 2026-12-22): 외경 1차 여유각 `od_pri_fn` 은 단일값일 때 변경 가능. `od_sec_fn` 등 다른 복합값은 그대로 막음. 콜릿 돌출 길이는 「1. Digitize EOT」 `overhang_length`(기존 기능으로 변경 가능).
- 선택형(enum) 값은 .tom 본문 한 줄을 직접 고쳐 바꿨다 — 파일 잠김 없음 · 시뮬레이션 정상(T5b 갭 속도 방식 default → specify, T6 OD Finish Pri - Sec → Pri - Only, 2026-12-14 ~ 15 실측 검증). 기록: [[projects/D6-평엔드밀-T시리즈-시뮬레이션]]

### 5-3-A. 가공 순서를 옮길 때 (2026-12-29 컴퓨터2)

- 가공 하나를 통째로 옮길 수 있다(`2FST_D6_T7` · `2FCF_D6_T11` 에서 확인). 파일 안에 다른 가공을 **순번으로 가리키는 칸**이 있어 새 순번에 맞춰야 한다. 안 맞추면 파일을 열 때 Warning 창이 뜬다.
- 고친 칸: 스텝 = 「C - Land Standard」 의 `linked_operation_name`(`mill_st.2.r_fg` → `mill_st.3.r_fg`) + Custom Page 1칸 / 면취 = Custom Page 2칸. 결과는 [[projects/드릴-스텝-3차형상-시뮬레이션]] §2-9.

### 5-3-B. Step Editor 이송 칸 (2026-12-29 컴퓨터2, 이동 명령으로 확인)

| 칸 | 정하는 것 |
|---|---|
| `impact_rate` | 진입 이송. 같은 프로파일의 황삭 · 정삭 진입에 함께 적용 |
| `roughing_rate` | 황삭 본 이동 이송 |
| `finish_rate` | 정삭 본 이동 이송 |
| `retract_rate` | 이탈 이송으로 보임(값을 바꿔 확인하지는 않음) |

- 프로파일마다 따로 있다. ⚠️ 둘레를 끝면 가공보다 먼저 깎게 옮기면 소재 끝이 앞으로 남아 **급속 여유가 줄어든다** — 진입 시작 X 와 처음 닿는 X 를 비교한다([[projects/드릴-스텝-3차형상-시뮬레이션]] §2-10).
- ⛔ **CIM3D 「충돌 없음」만으로 급속 접촉이 없다고 보지 않는다.** 스텝 `2FST_D6_T9` 는 급속으로 몸통에 약 0.03 mm 닿는데도 충돌로 표시되지 않았다(이동 명령 · 단면으로 확인, 추정값). 새 파일은 이동 명령에서 급속이 끝나는 자리와 소재 사이를 프로파일마다 잰다(같은 페이지 §2-11). 시험 파일 후보 11개를 계산으로 확인하니 4개가 닿는 것으로 나옴 — 다가갈 때뿐 아니라 **물러날 때**도 본다(§2-12).
- 진입선(LeadInLine)을 눕히면 급속 여유는 늘지만 맨 끝 형상이 바뀔 수 있다 — 끝 단면을 목표 치수와 비교한다.
- 소재 끝 위치는 「1. Digitize EOT」 측정값을 모든 가공이 따른다(igrind_cycles_en.pdf 44쪽).

### 5-4. 첫 생성본 — `4FCO_R05_T1.tom`

| 항목 | 값 | 신뢰도 |
|------|-----|--------|
| 바탕 | 4F CO | — |
| 바꾼 값 | 코너 R 0.5 mm · 외경 1차 여유각 12° · 「7. Endface Gash」 이송 120 mm/min | 추정값(시험용 입력값) |
| 시뮬레이션 | iGrind Simulation Complete (2026-11-23 11:27 KST) | 실측 검증 |
| 실가공 | 안 함 | 확인 필요 |

⚠️ 주의: 시뮬레이션 완료는 가공 조건 검증이 아니다. 실가공 전 테스트 → 측정 → 검증([[standards/테스트-기록-표준]]).

## 6. 갱신 · 문제 해결

- 서버 갱신: `server\index.js` 교체 → Claude 앱을 **완전히 종료**하고 다시 실행(창만 닫으면 설정을 다시 읽지 않음) [VEN-MCP-LOCAL-SERVERS].
- 연결이 안 될 때: 설정 파일 문법 · 경로가 절대 경로인지 확인 → 로그 `%APPDATA%\Claude\logs\mcp.log`(연결 전반) · `mcp-server-anca-toolroom.log`(서버 출력) [VEN-MCP-LOCAL-SERVERS].
- **Invalid Tool (Error 30)** (2026-12-28 컴퓨터2): 지금 휠로는 요구한 홈 깊이와 등 폭을 함께 만들 수 없다는 뜻. 등 폭을 줄이거나 코어 지름을 키우거나 훅각을 줄인다 — 비교표 [[projects/엔드밀-1차형상4종-시뮬레이션]] §3.
- ⚠️ Invalid Tool 상태에서 CIM3D 를 누르면 「Generating Simulation」이 33 % 에서 멈춘다. iGrind 의 Simulation Complete 를 확인한 뒤에만 CIM3D 로 보낸다. 멈췄으면 그 창의 Cancel 을 누른다.
- 휠팩 경고창(2026-12-28 컴퓨터2): 측정 표시가 없는 휠팩은 시뮬레이션에도 장착되지 않는다. **Skip 은 휠팩을 불러오지 않고 넘어가는 버튼**이다.
- 🔴 시뮬레이션 전용 휠팩은 이름을 `SIMONLY_` 로 시작한다. 실제로 재지 않았는데 「측정됨」으로 표시한 파일이라 장비(F · G)로 옮기면 충돌 위험이 있다 — [[projects/엔드밀-2차형상3종-시뮬레이션]] §3.

| 버전 | 바뀐 것 | 날짜 |
|------|------|------|
| v0.1.0 | 첫 판 — 휠 대응을 파일 순서로 매김(결과 폐기) | 2026-11-23 |
| v0.1.1 | 휠 번호를 아버 끝부터(역순)로 수정 | 2026-11-23 |
| v0.3.0 | 설정 파일 등록으로 동작 확인(공구 183 · 휠팩 36) | 2026-11-23 |
| v0.3.2 | CIM3D 창 찾기 수정(창 제목 CIMulator3D · P: 연결 드라이브) | 2026-12-14 |
| v0.4.0 | CIM3D 창 안 마우스 보기 조작 — 설치는 「매번 묻기」로 경준님 승인 뒤(15:40) · 이전본 index_v0.3.0_백업.js | 2026-12-14 |
| v0.5.0 | 정해진 화면 동작(열기 → 시뮬레이션 → CIM 3D → 단면) | 2026-12-15 |
| v0.5.1 | 메뉴 줄(맨 위 24 px) 클릭 막음 — v0.4.0 막음 실패 정정 | 2026-12-15 |
| v0.5.2 | 열기 창 「열기」 버튼 그림 찾아 누름 · CIM3D 메뉴 UI Automation · 입력 연결 뒤 창 전환 · 이전본 v0.5.1 · 0.5.0 · 0.4.0 _백업.js | 2026-12-15 |
| v0.5.3 | CIM3D 메뉴를 메뉴 번호(WM_COMMAND)로 실행 · 안내 문서 1 · 3 · 11 · 13절(Cross-Section 메뉴 정정 · 측정 프로브 방법 · 쓸 만한 메뉴 표) · 이전본 index_v0.5.2_백업.js | 2026-12-16 |
| v0.5.4 | Window 화면 전환 6개 · Cycle Time 「Calculate air time」 허용 · 안내 문서 14절 · 이전본 index_v0.5.3_백업.js · `anca-toolroom-0.5.3/0.5.4.mcpb` · 소스 zip | 2026-12-16 |
| v0.5.5 | 「Check collisions」 · 「Calculate」 버튼 · `od_pri_fn` 변경 · 안내 문서 15절 · 이전본 index_v0.5.4_백업.js · `anca-toolroom-0.5.5.mcpb` · 소스 zip | 2026-12-22 |
| v0.5.6 | 확인 창 처리 도구 `toolroom_igrind_prompt` · 안내 문서 갱신 · 이전본 index_v0.5.5_백업.js · 휠팩 장착 누르기 정상 확인 | 2026-12-28 |
| v0.5.7 | 제목 없는 「Warning」 창이 혼자 떠 있을 때만 닫기(인계 12-29b) | `확인 필요`(날짜) |
| v0.5.8 | 제목 없는 「Warning」 창 읽기 · OK 로 닫기 — 「Generating Simulation」 진행 창과 겹쳐 떠도 먼저 찾아 닫음 | 2026-12-29 |

- 옛 버전 정리(2026-12-16 결정): ToolRoom연동 폴더의 v0.3.0 ~ v0.5.1 묶음 · 소스 · 서버 백업 16개를 `_이전버전` 폴더로 **옮긴다(삭제 없음)** — `이전버전_정리.bat` 경준님 실행 차례.

## 7. 확인 필요

- .tom 경로 길이 한계의 정확한 값(100 ~ 105 byte 사이).
- ToolRoom 버전 표기: 컴퓨터2 「9.22 patch 60.15 / Build 682」 ↔ 위키의 장비 iGrind 「RN32.1-1」([[cadcam/원통연삭-넥-시험-AFCY-D3-2026-10-20]]) · 「사내 ToolRoom은 RN35」([[projects/ANCA-장비-투자-생산력강화-검토]]) — 같은 버전을 다르게 적은 것인지, PC마다 다른 것인지 미확인.
- ~~연동 v0.5.7 에서 바뀐 내용(2026-12-29 인계서에는 v0.5.8 만 있음).~~ → 해소(2026-12-29 인계 12-29b, §6). 배포 날짜만 미확인.
- 생성 공구 `4FCO_R05_T1.tom` 실가공 결과.
- ~~CIM3D 메뉴 펼친 항목 읽기 — UI Automation 으로 펼침 확인 안 됨(2026-12-15).~~ → 해소(2026-12-16): v0.5.3 메뉴 번호 방식으로 대체.
- CIMulator3D 2014 User Manual 절 번호(7.2 · 7.3 · 7.6 · 11.1.6 · 11.3.3 · 11.4.3 · 11.4.4) — 컴퓨터2 열람 전달, 컴퓨터1 원문 미대조(사본 없음).

## 8. 변경 이력

| 날짜 | 변경 | 사유 | 양산 적용 |
|------|------|------|------|
| 2026-12-29 | §5-3-B 추가 — CIM3D 충돌 검사로 급속 접촉이 안 걸러짐 | 컴퓨터2 인계(12-29g 급속여유) | 해당 없음 |
| 2026-12-29 | §5-3-B 신규 — Step Editor 이송 칸 · 급속 여유 주의 | 컴퓨터2 인계(12-29f 진입이송) | 해당 없음 |
| 2026-12-29 | §5-3-A 신규 — 가공 순서를 옮길 때 순번 참조 맞추기 | 컴퓨터2 인계(12-29e 순서_이송) | 해당 없음 |
| 2026-12-29 | v0.5.8 — 제목 없는 「Warning」 창 처리 | 컴퓨터2 인계(12-29a 드릴근거_면취_스텝드릴) — decisions 2026-12-29 (2) | 해당 없음 |
| 2026-12-28 | v0.5.6 — 확인 창 처리 도구 · 휠팩 경고창 Skip 뜻 · 시뮬레이션 전용 휠팩 주의 | 컴퓨터2 인계 12-28d 2차형상3종 — decisions 2026-12-28 (6) | 해당 없음 |
| 2026-12-28 | §6 Invalid Tool(Error 30) 뜻과 대응 · CIM3D 멈춤 주의 추가 | 컴퓨터2 인계 12-28c 1차형상4종 — decisions 2026-12-28 (5) | 해당 없음 |
| 2026-11-23 | 신규 작성 | decisions 2026-11-23 (3) ~ (6) 을 위키 페이지로 | 해당 없음(생성 파일은 시험용) |
| 2026-12-22 | v0.5.5 — 충돌 검사 · 최소 돌출 버튼 · 1차 여유각 변경 · §3-1 Minimum Protrusion · §5-3 예외 | 컴퓨터2 인계 12-22 2F_돌출37_여유각 — decisions 2026-12-22 (12) | 해당 없음 |
| 2026-12-16 | v0.5.3 · v0.5.4 · CIM3D 설치 위치 · 설명서 · §3-1 쓸 만한 메뉴(Cross-Section = Window 메뉴 정정) · 옛 버전 정리 · 확인 필요 1건 해소 | 컴퓨터2 인계 12-16 연동v053_v054_최종2 — decisions 2026-12-16 (2) · (3) | 해당 없음 |
| 2026-12-15 | v0.3.2 ~ v0.5.2 · 설치 위치 · 기능 · 보안 정정 · 선택형 값 직접 수정 추가(기존 v0.3.0 표기 보존) | 컴퓨터2 인계 12-14 · 12-15 — decisions 2026-12-14 (5) · 2026-12-15 (1) | 해당 없음 |

## 9. 관련 페이지

- [[cadcam/CAD-3D-프로그램-역할-정의]] — Claude 연결 프로그램 역할(연삭 원본은 ANCA ToolRoom)
- [[cadcam/Blender-3D-시각화-MCP-연동]] — 같은 방식(로컬 MCP)의 다른 연동
- [[cadcam/재연마-프로그램-워크플로우]] — iGrind/ToolRoom 작업 흐름
- [[cadcam/iGrind-원통연삭-넥가공-2JJCR040010200]] — iGrind 화면의 Pack / Wheel 표기 사례
- [[machines/anca-cnc-tool-grinder]] — 장비
- [[tools/wheels/index]] — 휠 원주속도 기준
- [[projects/D6-평엔드밀-T시리즈-시뮬레이션]] — 이 연동으로 만든 D6 평 엔드밀 T1 ~ T6 시험 파일 · CIM3D 단면 기록
