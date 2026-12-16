# -*- coding: utf-8 -*-
"""재연마 진행 문의 — 답 문장 · 생산팀 확인 판정 · 붙여넣기 찾기 (공통, 2026-12-16 Cowork)

근거: decisions 2026-12-14 (4)(예상 출고로 답 · 생산팀에 묻는 4가지) · 2026-12-16 (1)(공통 파일 · 붙여넣기 칸 B안 · 견적 톡과 따로)
진행 판정(단계 · 예상출고 · 늦으면 · 지연)은 erp/as_tracker.py 가 계산한다. 이 파일은 그 결과(as_tracker.json 「수주」 한 건)를
고객에게 보낼 **한 문장**과 **생산팀 확인 여부**로 바꾸는 규칙만 가진다 — 규칙을 여기 한 곳에만 둔다.

쓰는 곳(모두 이 파일을 불러 씀 — 따로 문장을 만들지 않는다):
  scripts/kakao_bot/build_ship_json.py   카톡 봇 출하 자료(ship.json 의 ans · chk)
  erp/as_tracker_html.py                 재연마 진행 조회 화면 — 붙여넣기 칸(답 문장은 미리 계산해 넣음, 찾기는 화면 JS 가 아래 find 와 같은 규칙)
  erp/erp_gui.py                         TricoERP 뷰어 영업팀 「재연마 진행 문의」 탭

answer(x) → {'kind': '출고' | '예상' | '확인', 'text': 고객에게 보낼 문장, 'check': 생산팀 확인 여부, 'why': 직원용 사유}
  · 출고                → 「12월 9일 출고되었습니다.」
  · 날짜로 답하는 건      → 「12월 21일 출고 예정입니다(늦으면 12월 24일).」 · 일부 출고면 앞에 「12월 9일 일부 출고되었고, 나머지는 」
  · 생산팀 확인(4가지 중 화면으로 알 수 있는 것 + 예상 없음) → 「확인 뒤 안내드리겠습니다.」 + why
      외주 단계 · 외주 품목 있음 / 지연 3일 넘음 / 출하 보류 · 정리 필요 / 예상 날짜 없음(표본 적음 · 자투리)
      화면에 없는 물건은 find 가 못 찾을 때(화면 쪽에서 표시), 우선 · 분할 출고 요청은 문의 내용이라 사람이 판단
  · text 에는 사유 · 보류 메모 · 지연 일수를 넣지 않는다(고객에게 그대로 보낼 문장). 사유는 why 에만.
find(text, orders) → {'how': 찾은 방법, 'hits': [수주 …]} — 붙여 넣은 글에서 접수번호 10자리 · A/S 요청번호 · 거래처 코드 6자리 · 거래처 이름 순으로 찾음
사용(시험): python scripts/regrind_answer.py [as_tracker.json]  — 단계 · 판정별 건수만(이름 출력 없음)
"""
import json, os, re, sys

LATE_ASK = 3                       # 지연이 3일 넘으면 생산팀 확인(decisions 2026-12-14 (4) ②)
CHECK_TEXT = '확인 뒤 안내드리겠습니다.'
MAX_HITS = 20
_STRIP = re.compile(r'\(주\)|㈜|주식회사|\(유\)|유한회사|\s+')


def kd(d):
    """2026-12-17 → 12월 17일"""
    d = str(d or '')
    return f'{int(d[5:7])}월 {int(d[8:10])}일' if len(d) >= 10 else ''


def answer(x):
    st, out = x.get('단계', ''), x.get('출고일')
    if st == '출고':
        return {'kind': '출고', 'text': f'{kd(out)} 출고되었습니다.' if out else '출고되었습니다.', 'check': False, 'why': ''}
    why = []
    if x.get('보류'):
        why.append(f"출하 보류({x['보류']})" if isinstance(x['보류'], str) else '출하 보류')
    if x.get('정리필요'):
        why.append('120일 넘게 안 나감 — 정리 필요')
    if st == '외주':
        why.append('외주 단계 — 돌아오는 날이 화면에 없음')
    elif x.get('외주 품목'):
        why.append('외주 품목 있음 — 돌아오는 날이 화면에 없음')
    late_d = int(x.get('지연일') or 0)
    if x.get('지연') and late_d > LATE_ASK:
        why.append(f'지연 {late_d}일(3일 넘음)')
    eta, late = x.get('예상출고'), x.get('늦으면')
    if not why and not eta:
        why.append('거의 다 나감 — 남은 수량 확인' if x.get('자투리') else (x.get('예상근거') or '예상 날짜 없음'))
    part = f'{kd(out)} 일부 출고되었고, 나머지는 ' if st == '출고(일부)' and out else ''
    if why:
        return {'kind': '확인', 'text': (part + CHECK_TEXT) if part else CHECK_TEXT, 'check': True, 'why': ' · '.join(why)}
    body = f'{kd(eta)} 출고 예정입니다' + (f'(늦으면 {kd(late)})' if late and late != eta else '') + '.'
    return {'kind': '예상', 'text': part + body, 'check': False, 'why': ''}


def _norm(s):
    return _STRIP.sub('', str(s or '')).lower()


def _order(hits):
    """출고 전 먼저(접수 최근 순) → 출고(최근 순)"""
    op = sorted([h for h in hits if h.get('단계') != '출고'], key=lambda h: str(h.get('접수일', '')), reverse=True)
    dn = sorted([h for h in hits if h.get('단계') == '출고'], key=lambda h: str(h.get('출고일') or ''), reverse=True)
    return (op + dn)[:MAX_HITS]


def find(text, orders):
    t = str(text or '')
    nums = re.findall(r'(?<!\d)\d{10}(?!\d)', t)
    if nums:
        hits = [o for n in dict.fromkeys(nums) for o in orders if str(o.get('so_no')) == n]
        if hits:
            return {'how': '접수번호', 'hits': hits}
    toks = set(re.findall(r'[0-9A-Za-z-]{6,}', t))
    hits = [o for o in orders if toks & {str(a) for a in (o.get('A/S요청') or [])}]
    if hits:
        return {'how': 'A/S 요청번호', 'hits': _order(hits)}
    codes = set(re.findall(r'(?<!\d)\d{6}(?!\d)', t))
    hits = [o for o in orders if str(o.get('거래처코드')) in codes]
    if hits:
        return {'how': '거래처 코드', 'hits': _order(hits)}
    nt = _norm(t)
    names = {_norm(o.get('거래처')) for o in orders}
    names = {n for n in names if len(n) >= 2 and n in nt}
    hits = [o for o in orders if _norm(o.get('거래처')) in names]
    if hits:
        return {'how': '거래처 이름', 'hits': _order(hits)}
    return {'how': '', 'hits': []}


if __name__ == '__main__':
    from collections import Counter
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, 'erp', 'snapshot', 'as_tracker.json')
    d = json.load(open(src, encoding='utf-8'))
    c = Counter((x['단계'], answer(x)['kind']) for x in d['수주'])
    print(f"자료 {d.get('만든시각_KST')} · 수주 {len(d['수주'])}건")
    for (st, k), n in sorted(c.items()):
        print(f'  {st:6s} → {k}: {n}')
