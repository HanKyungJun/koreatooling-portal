# -*- coding: utf-8 -*-
"""카톡 봇 출하 자료 만들기 (2026-12-11 Cowork, decisions 2026-12-11 (2) ⑤ · (5))

erp/snapshot/as_tracker.json(진행 현황 자동 추적 결과) → outputs/kakao_bot/ship.json — 서버(KV)에 올리는 최소 칸만:
  {made, orders:[{so 수주번호, code 거래처 코드, date 접수일, stage 단계, eta 예상 출고, late 늦으면, out 출고일,
                  ans 답 문장, chk 생산팀 확인, dl 지연 영업일(2026-12-24)}]}
  ans · chk 는 scripts/regrind_answer.py(공통 규칙)로 만든다 — 봇이 따로 문장을 만들지 않게(2026-12-16, decisions 2026-12-16 (1)).
  ans 에는 사유 · 보류 메모를 넣지 않는다(고객에게 그대로 보내는 문장).
거래처 이름 · 품목 · 수량 · 금액 · A/S 번호는 넣지 않는다. 보류 · 정리 필요 건은 빼고, 출고 건은 as_tracker 가 남긴 최근 것만.
올리기(2027-01, 회사 계정 KV 만든 뒤): npx.cmd wrangler kv key put --binding SHIP orders --path ship.json --remote
사용: python scripts/kakao_bot/build_ship_json.py [as_tracker.json]
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from regrind_answer import answer   # 공통 답 문장 규칙(2026-12-16)
# 2026-12-24 --names: 거래처 이름(nm)을 넣은 자료를 ship_names.json 으로 따로 만든다(기본은 이름 없음 — 실수로 올리지 않게)
NAMES = '--names' in sys.argv
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
SRC = ARGS[0] if ARGS else os.path.join(ROOT, 'erp', 'snapshot', 'as_tracker.json')
OUT = os.path.join(ROOT, 'outputs', 'kakao_bot', 'ship_names.json' if NAMES else 'ship.json')
KEEP = ('so', 'code', 'date', 'stage', 'eta', 'late', 'out', 'ans', 'chk', 'dl') + (('nm',) if NAMES else ())

d = json.load(open(SRC, encoding='utf-8'))
orders = []
for x in d.get('수주', []):
    if x.get('보류') or x.get('정리필요'):
        continue
    a = answer(x)
    orders.append({'so': x['so_no'], 'code': str(x['거래처코드']), 'date': x['접수일'], 'stage': x['단계'],
                   'eta': x.get('예상출고'), 'late': x.get('늦으면'), 'out': x.get('출고일'),
                   'ans': a['text'], 'chk': a['check'],
                   'dl': int(x.get('지연일') or 0) if x.get('지연') else 0})   # 2026-12-24 지연 영업일(봇 「지연」 목록)
if NAMES:
    nm = {x['so_no']: x['거래처'] for x in d.get('수주', [])}
    for o in orders:
        o['nm'] = nm[o['so']]
ship = {'made': d.get('만든시각_KST', ''), 'orders': orders}
assert all(set(o) == set(KEEP) for o in orders)            # 칸이 늘면 멈춤(이름 · 수량이 섞이지 않게)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(ship, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'출하 자료: {OUT} · 수주 {len(orders)}건 · 기준 {ship["made"]} · {os.path.getsize(OUT):,} B')
