# -*- coding: utf-8 -*-
"""regrind_answer.py 시험 — 가짜 자료(regrind_answer_cases.json) + 실제 스냅숏(있으면, 이름 출력 없음). 2026-12-16
사용: python scripts/test_regrind_answer.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from regrind_answer import answer, find
C = json.load(open(os.path.join(HERE, 'regrind_answer_cases.json'), encoding='utf-8'))
O = {o['so_no']: o for o in C['orders']}
bad = 0
for c in C['answer']:
    a = answer(O[c['so']])
    ok = a['kind'] == c['kind'] and a['check'] == c['check'] and a['text'] == c['text'] and c.get('why', '') in a['why']
    bad += not ok
    print('통과' if ok else '실패', c['so'], a)
for c in C['find']:
    r = find(c['text'], C['orders'])
    got = [h['so_no'] for h in r['hits']]
    ok = r['how'] == c['how'] and got == c['so']
    bad += not ok
    print('통과' if ok else '실패', repr(c['text'][:24]), r['how'], got)
snap = os.path.join(os.path.dirname(HERE), 'erp', 'snapshot', 'as_tracker.json')
if os.path.exists(snap):
    d = json.load(open(snap, encoding='utf-8'))
    A = [answer(x) for x in d['수주']]
    leak = [a for a, x in zip(A, d['수주']) if any(str(v) in a['text'] for v in (x.get('보류'), x.get('거래처')) if isinstance(v, str) and v)]
    ok = not leak and all(a['text'].endswith('.') for a in A) and all(a['why'] for a in A if a['check'])
    bad += not ok
    print('통과' if ok else '실패', f'실제 스냅숏 {len(A)}건 — 문장에 거래처 · 보류 메모 없음 · 확인 건은 사유 있음')
    for x in d['수주']:           # 자기 접수번호로 자기 자신을 찾는지
        if find(f"{x['so_no']} 문의", d['수주'])['hits'][:1] != [x]:
            bad += 1; print('실패 찾기', x['so_no']); break
    else:
        print('통과', f"실제 스냅숏 접수번호 찾기 {len(d['수주'])}건")
print('결과:', '모두 통과' if not bad else f'실패 {bad}')
sys.exit(1 if bad else 0)
