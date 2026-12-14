#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
worklog.md 핸드오프 블록 -> 위클리 캘린더(아티팩트 사본) CLAUDE_WORK — 하루 한 줄
실행: python scripts/update_calendar_claude_work.py
출력: private_local\calendar\weekly-calendar-overview.html(아티팩트 사본) CLAUDE_WORK 갱신
      (사이드바 반영은 16:00 배치의 export_calendar_data.py → 드라이브 → 아티팩트가 열릴 때 읽음)

[2026-12-11 개정] 하루 한 줄 요약만 쓴다 — 한경준님 지시
  「클로드 작업 기록은 한 줄 요약만. 뭔 소리인지 모르는 요약으로 적어 두지 말 것」
  옛 방식(「- 한 일:」 본문에서 볼드 · 머리말을 잘라 하루 최대 3개)은 「01~11:2x KST:」
  「모순 없음.」 같은 파편을 만들었다(2026-12-11 사본 126일 중 대부분). 원본 .bak_20261211.
  하루 한 줄을 정하는 순서:
    1. 그날 worklog 블록의 「- 캘린더: …」 줄 — 같은 날 블록이 여럿이면 번호(#N)가 가장 큰 것
       (세션 끝에 Claude 가 그날 앞 세션까지 합쳐 알아듣게 쓴다, CLAUDE.md §0-B)
    2. private_local\calendar\claude_daily.tsv (날짜<TAB>한 줄) — 12-11 옛 기록을 다시 쓴 것
    3. 그날 마지막 블록 제목(예약 점검 블록 제외)에서 「핸드오프 —」 · 「(Cowork)」 를 뗀 것
  일일보고 점검 · 주간 브리핑 · 스케줄러 진단 같은 예약 실행 블록만 있는 날은 넣지 않는다.
  CLAUDE_WORK 는 매번 이 규칙으로 통째로 다시 만든다(규칙에 걸리지 않는 옛 날짜 줄은 그대로 둠).

[2026-11-19] 새 PC 이전 — 사본 경로로 바꿈(decisions 2026-11-19 (3)). 시험용 경로는 환경변수 CALENDAR_HTML.
"""
import sys, io, re, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from pathlib import Path

BASE     = Path(__file__).resolve().parent.parent
WORKLOG  = BASE / 'wiki' / '_handoff' / 'worklog.md'
WORKLOG_ARCHIVE = BASE / 'wiki' / '_handoff' / 'worklog-archive'
ARTIFACT = Path(os.environ.get('CALENDAR_HTML') or
                BASE / 'private_local' / 'calendar' / 'weekly-calendar-overview.html')
DAILY_TSV = Path(os.environ.get('CALENDAR_DAILY_TSV') or
                 BASE / 'private_local' / 'calendar' / 'claude_daily.tsv')
LOG      = BASE / 'wiki' / 'reports' / 'daily' / 'run.log'

MAX_LABEL_LEN = 40  # 캘린더 칸 한 줄

# (태그, 키워드 목록) 순서대로 먼저 맞는 것. 빈 목록 = 기본값
TAG_RULES = [
    ('cl-wiki',   ['위키', '페이지']),
    ('cl-data',   ['KPI', '데이터', '분석', '집계', '출하', '매출', '수주']),
    ('cl-portal', ['포털', '웹', '화면', '시범판', '폼']),
    ('cl-report', ['보고서', '보고', '발표', '회의록', '대사집']),
    ('cl-auto',   ['자동', '알림', '스크립트', '예약']),
    ('cl-infra',  []),
]

# 예약 실행 · 점검만 한 블록 — 하루 한 줄 후보에서 뺀다
ROUTINE = re.compile(r'일일보고서?\s*(재)?점검|주간\s*브리핑|스케줄러\s*진단')


def log(msg):
    print(msg)
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(msg + '\n')
    except Exception:
        pass


def guess_tag(label: str) -> str:
    for tag, keywords in TAG_RULES:
        if keywords and any(kw in label for kw in keywords):
            return tag
    return 'cl-infra'


def read_all_worklogs() -> str:
    parts = []
    if WORKLOG.exists():
        parts.append(WORKLOG.read_text(encoding='utf-8-sig'))
    if WORKLOG_ARCHIVE.is_dir():
        for p in sorted(WORKLOG_ARCHIVE.glob('*.md')):
            parts.append(p.read_text(encoding='utf-8-sig'))
    return '\n'.join(parts)


def tidy(s: str) -> str:
    s = re.sub(r'`([^`]*)`', r'\1', s)
    s = re.sub(r'\*\*|~~', '', s)
    s = re.sub(r'\s+', ' ', s).strip(' ·—-')
    if len(s) > MAX_LABEL_LEN:                     # 「 · 」 경계에서 자름
        cut = s[:MAX_LABEL_LEN]
        i = cut.rfind(' · ')
        s = (cut[:i] if i >= 12 else cut).strip(' ·')
    return s


def title_topic(head: str) -> str:
    t = re.sub(r'^\d{4}-\d{2}-\d{2}\s*(?:\([^)]*\))?\s*', '', head)
    t = re.sub(r'^(?:Cowork\s*)?핸드오프\s*(?:—|-)?\s*', '', t)
    t = re.sub(r'\s*\((?:Cowork|Code|챗|Chat)[^)]*\)\s*$', '', t)
    t = re.sub(r'^(?:—\s*)?(?:Cowork|Code|챗)(?:\([^)]*\))?\s*(?:·|—)?\s*', '', t)
    t = re.sub(r'(?:세션 시작|세션 마무리|오늘 전체 정리)\s*·?\s*', '', t)
    t = tidy(t)
    return t if len(t) >= 5 else ''


def from_worklog(text: str) -> dict:
    """날짜 → 한 줄. 「- 캘린더:」 줄이 있으면 그것, 없으면 마지막 블록 제목"""
    cal, title = {}, {}
    for block in re.split(r'(?m)^## ', text)[1:]:
        head = block.split('\n', 1)[0].strip()
        m = re.match(r'(\d{4}-\d{2}-\d{2})', head)
        if not m:
            continue
        d = m.group(1)
        n_m = re.search(r'\(#?(\d+)', head)
        n = int(n_m.group(1)) if n_m else 0
        c = re.search(r'(?m)^-\s*\*{0,2}캘린더\*{0,2}\s*:\s*(.+)$', block)
        if c and tidy(c.group(1)):
            if d not in cal or n > cal[d][0]:
                cal[d] = (n, tidy(c.group(1)))
        if ROUTINE.search(head):
            continue
        topic = title_topic(head)
        if topic and (d not in title or n > title[d][0]):
            title[d] = (n, topic)
    return {d: v[1] for d, v in cal.items()}, {d: v[1] for d, v in title.items()}


def from_tsv() -> dict:
    out = {}
    if DAILY_TSV.exists():
        for line in DAILY_TSV.read_text(encoding='utf-8-sig').splitlines():
            if not line.strip() or line.startswith('#') or '\t' not in line:
                continue
            d, s = line.split('\t', 1)
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}', d.strip()) and tidy(s):
                out[d.strip()] = tidy(s)
    return out


def main():
    if not ARTIFACT.exists():
        log(f'[calendar-work] ERROR - artifact not found: {ARTIFACT}')
        sys.exit(1)

    cal, title = from_worklog(read_all_worklogs())
    tsv = from_tsv()
    lines = dict(title)
    lines.update(tsv)
    lines.update(cal)

    raw = ARTIFACT.read_bytes().decode('utf-8')
    nl = '\r\n' if '\r\n' in raw else '\n'
    html = raw.replace('\r\n', '\n')
    m = re.search(r'const CLAUDE_WORK = \{\n(.*?)\n\};', html, re.S)
    if not m:
        log('[calendar-work] ERROR - CLAUDE_WORK marker not found')
        sys.exit(1)

    keep = {}                       # 규칙에 걸리지 않는 옛 날짜 줄은 그대로
    for lm in re.finditer(r'(?m)^  "(\d{4}-\d{2}-\d{2})":\[.*\],?$', m.group(1)):
        if lm.group(1) not in lines:
            keep[lm.group(1)] = lm.group(0).rstrip(',')

    rows = dict(keep)
    for d, s in lines.items():
        s = s.replace('\\', '/').replace('"', "'")
        rows[d] = f'  "{d}":[{{t:"{guess_tag(s)}",l:"🤖 {s}"}}]'
    body = ',\n'.join(rows[d] for d in sorted(rows)) + ','

    new_html = html[:m.start(1)] + body + html[m.end(1):]
    if new_html == html:
        log('[calendar-work] SKIP - no change')
        return
    ARTIFACT.write_bytes(new_html.replace('\n', nl).encode('utf-8'))
    log(f'[calendar-work] OK - 하루 한 줄 {len(lines)}일 '
        f'(캘린더 줄 {len(cal)} · 다시 쓴 기록 {len(tsv)} · 제목 {len(set(title) - set(tsv) - set(cal))})'
        f' · 그대로 둔 옛 줄 {len(keep)}')


if __name__ == '__main__':
    main()
