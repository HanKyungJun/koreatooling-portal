# -*- coding: utf-8 -*-
"""카톡 봇 사용량 보기 (2026-12-24 Cowork, decisions 2026-12-24 (12))

서버 기록(카톡 번호 · 메뉴 · 시각)을 읽어 PC 명단 엑셀의 이름과 맞춘다. 이름은 PC 에서만 붙는다.
결과: 화면 표 + private_local/카톡봇_사용량.xlsx(git 제외) — 사람별 · 날짜별 · 메뉴별. 읽기만 하고 서버 기록은 바꾸지 않는다.
사용: private_local\\카톡봇_사용량.bat 두 번 누르기  또는  python scripts\\kakao_bot\\usage_report.py [--no-open]
"""
import os, sys, unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from usage_db import ROOT, query

NAMES = os.environ.get('KAKAO_BOT_NAMES') or os.path.join(ROOT, 'private_local', 'kakao_bot_명단.xlsx')
OUT = os.environ.get('KAKAO_BOT_REPORT') or os.path.join(ROOT, 'private_local', '카톡봇_사용량.xlsx')
SQL = 'SELECT uid, substr(at,1,10) AS d, menu, found, COUNT(*) AS n, MAX(at) AS last FROM use_log GROUP BY uid, d, menu, found'

def people():
    """카톡 번호 → (구분, 이름). 같은 번호가 두 줄이면 이름을 이어 붙이고 구분은 첫 줄"""
    ws = openpyxl.load_workbook(NAMES, data_only=True)['명단']
    head = [str(c.value or '').strip() for c in ws[1]]
    P = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        g = lambda h: str(row[head.index(h)] or '').strip()
        key, kind, name = g('카톡 번호'), g('구분'), g('이름') or '(이름 없음)'
        if not key or kind == '거래처':
            continue
        if key in P:
            P[key] = (P[key][0], P[key][1] + ' · ' + name)
        elif g('사용').upper() not in ('X', 'N'):
            P[key] = (kind, name)
        else:
            P[key] = ('사용 중지', name)
    return P

def summarize(rows, P, today):
    day = datetime.strptime(today, '%Y-%m-%d')
    d7, d30 = [(day - timedelta(days=k)).strftime('%Y-%m-%d') for k in (6, 29)]   # 오늘 포함 7일 · 30일
    A = {k: {'7': 0, '30': 0, 'all': 0, 'no': 0, 'menu': Counter(), 'last': ''} for k in P}
    days, menus = defaultdict(Counter), defaultdict(lambda: [0, 0])
    for r in rows:
        a = A.setdefault(r['uid'], {'7': 0, '30': 0, 'all': 0, 'no': 0, 'menu': Counter(), 'last': ''})
        n, d = r['n'], r['d']
        a['all'] += n; a['7'] += n if d >= d7 else 0; a['30'] += n if d >= d30 else 0
        a['no'] += 0 if r['found'] else n
        a['menu'][r['menu']] += n; a['last'] = max(a['last'], r['last'])
        days[d][r['uid']] += n
        menus[r['menu']][0] += n; menus[r['menu']][1] += 0 if r['found'] else n
    who = lambda k: P.get(k, ('명단에 없음', k[:6] + '…'))
    order = sorted(A, key=lambda k: (who(k)[0] != '직원', -A[k]['7'], -A[k]['all'], who(k)[1]))
    T1 = [['구분', '이름', '최근 7일', '최근 30일', '전체', '답 못 찾음', '많이 쓴 메뉴', '마지막 사용']]
    for k in order:
        a = A[k]
        T1.append([*who(k), a['7'], a['30'], a['all'], a['no'], ' · '.join(f'{m} {n}' for m, n in a['menu'].most_common(3)) or '-', a['last'][:16] or '아직 안 씀'])
    st = [k for k in order if who(k)[0] == '직원']
    T1.append(['직원 합계', f'{len(st)}명', *[sum(A[k][c] for k in st) for c in ('7', '30', 'all', 'no')], '', ''])
    T2 = [['날짜', *[who(k)[1] for k in order], '합계']] + [[d, *[days[d][k] for k in order], sum(days[d].values())] for d in sorted(days, reverse=True)]
    T3 = [['메뉴', '횟수', '답 못 찾음']] + [[m, *v] for m, v in sorted(menus.items(), key=lambda x: -x[1][0])]
    return T1, T2, T3

def show(T):
    w = lambda s: sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in str(s))
    W = [max(w(r[i]) for r in T) for i in range(len(T[0]))]
    for r in T:
        print('  ' + '  '.join(str(c) + ' ' * (W[i] - w(c)) for i, c in enumerate(r)))

def save(tables, stamp):
    wb = openpyxl.Workbook(); wb.remove(wb.active)
    for name, T in tables:
        ws = wb.create_sheet(name)
        ws.append([f'카톡 봇 사용량 — {name} ({stamp} 기준, 한국 시각)']); ws['A1'].font = Font(bold=True, size=13)
        ws.append(['버튼을 한 번 누르는 것도 1번으로 셉니다. 봇테스트 줄은 시험용이라 직원 합계에서 뺍니다.'])
        for r in T:
            ws.append(r)
        for c in ws[3]:
            c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F3A5F'); c.alignment = Alignment(horizontal='center')
        for i in range(len(T[0])):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i + 1)].width = min(44, 4 + max(sum(2 if ord(ch) > 255 else 1 for ch in str(r[i])) for r in T))
        ws.freeze_panes = 'A4'
    try:
        wb.save(OUT)
    except PermissionError:
        sys.exit(f'⛔ 엑셀이 열려 있어 저장 못 함 — 닫고 다시 실행하세요: {OUT}')

def main():
    rows, err = query(SQL)
    if err:
        sys.exit('⛔ 서버 기록을 못 읽음 — 로그인(npx.cmd wrangler login)과 setup_usage.py 실행 여부를 확인하세요\n' + err)
    now = datetime.now(timezone(timedelta(hours=9)))
    T = summarize(rows, people(), now.strftime('%Y-%m-%d'))
    names = ('사람별', '날짜별', '메뉴별')
    for n, t in zip(names, T):
        print(f'\n■ {n}'); show(t)
    save(list(zip(names, T)), now.strftime('%Y-%m-%d %H:%M'))
    print('\n저장:', OUT)
    if os.name == 'nt' and '--no-open' not in sys.argv:
        os.startfile(OUT)

if __name__ == '__main__':
    main()
