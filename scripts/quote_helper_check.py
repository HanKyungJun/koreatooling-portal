#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""견적 응답 도우미 대조 — 검수 문항 전부를 「HTML 안의 엔진(node)」 ↔ quote_price.py 로 (2026-12-10 Code, 코드 카드 quote-helper-2026-12-10)

① price_acceptance_cases.py 를 출력 폴더\검수 에 돌려 문항 JSON(대표 문항 · 전체 구간 경계 · 여러 줄 견적)을 만든다
② 견적응답도우미.html 에서 <script id="price-data|price-core|quote-core"> 를 그대로 꺼내 node 로 돌린다(화면이 쓰는 코드 그대로)
③ 비교
   대표 문항   : 줄 하나로 — JS QuoteHelper.priceLine(입력, 3) ↔ quote_price.price_line(lk, 입력, 3)
   구간 경계   : JS PriceLookup.priceOne ↔ 검수 JSON 기대값(price_lookup.price_one)
   여러 줄 견적: JS QuoteHelper.quoteRow ↔ quote_price.quote_row(지금 계산) ↔ 검수 JSON 「여러 줄 견적」(시트와 같은 값)
   붙여넣기    : 여러 줄 견적 중 규격 · 수량 줄 수가 같은 것을 「규격 / 수량」 줄로 바꿔 quotePaste ↔ quote_row
   비교 항목: 상태 · 품목명(띄어쓰기 무시) · 정가(OK 줄만) · 소계 · 후보(이름 · 상태 · OK 정가) · 합계 · 완결 · 대상 여부. 메모 문구는 엔진마다 달라 비교 안 함
실행: python scripts\quote_helper_check.py [견적응답도우미.html]
"""
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
KST = datetime.timezone(datetime.timedelta(hours=9))


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob(os.path.join(ROOT, 'outputs', 'quote_helper_*', '견적응답도우미.html')))[-1]
    out = os.path.join(os.path.dirname(html), '검수')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'price_acceptance_cases.py'), out], capture_output=True, text=True, encoding='utf-8',
                       env=dict(os.environ, PYTHONIOENCODING='utf-8'))
    if r.returncode != 0:
        sys.exit('price_acceptance_cases.py 실패: ' + (r.stderr or '')[-600:])
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-400:])
    J = json.load(open(os.path.join(out, '재연마견적_검수문항.json'), encoding='utf-8'))

    import quote_price as qp
    lk = qp.get_lookup()
    H = open(html, encoding='utf-8').read()
    parts = {}
    for k in ('price-data', 'price-core', 'quote-core'):
        m = re.search(rf'<script id="{k}">(.*?)</script>', H, re.S)
        parts[k] = m.group(1).replace('<\\/', '</')
    tmp = tempfile.mkdtemp()
    for k, v in parts.items():
        open(os.path.join(tmp, k + '.js'), 'w', encoding='utf-8').write(v)
    QTY = 3
    PASTE = [q for q in J['quotes'] if q['applicable'] and len(q['spec'].split(' / ')) == len(str(q['qty']).split(' / '))]
    inp = dict(cases=[c['input'] for c in J['cases']], edges=[[e['key'], e['dia']] for e in J['edges']],
               quotes=[dict(cat=q['category'], mat=q['material'], spec=q['spec'], qty=q['qty']) for q in J['quotes']],
               pastes=['\n'.join(f'{s} / {n}' for s, n in zip(q['spec'].split(' / '), str(q['qty']).split(' / '))) for q in PASTE],
               qty=QTY)
    json.dump(inp, open(os.path.join(tmp, 'in.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    runner = r'''
global.window = global; const fs = require('fs'), d = process.argv[2];
for (const k of ['price-data', 'price-core', 'quote-core']) eval(fs.readFileSync(d + '/' + k + '.js', 'utf8'));
const I = JSON.parse(fs.readFileSync(d + '/in.json', 'utf8'));
const L = x => ({status: x.status, name: x.name, price: x.status === 'OK' ? x.price : null, subtotal: x.subtotal,
  options: x.options.map(o => [o.name, o.status, o.status === 'OK' ? o.price : null])});
const R = r => ({applicable: r.applicable, total: r.total, complete: r.complete, lines: r.lines.map(L)});
const o = {cases: I.cases.map(q => L(QuoteHelper.priceLine(q, I.qty, ''))),
  edges: I.edges.map(([k, dia]) => { const [m, s, p, c, b] = k.split('|'); const r = PriceLookup.priceOne(b === '2' ? 2 : 4, s, dia, m, p, c);
    return {name: r.name, status: r.status, price: r.status === 'OK' ? r.price : null}; }),
  quotes: I.quotes.map(q => R(QuoteHelper.quoteRow(q))), pastes: I.pastes.map(t => R(QuoteHelper.quotePaste(t)))};
process.stdout.write(JSON.stringify(o));
'''
    open(os.path.join(tmp, 'run.js'), 'w', encoding='utf-8').write(runner)
    node = shutil.which('node')
    if not node:
        sys.exit('node 없음 — 대조 못 함')
    p = subprocess.run([node, os.path.join(tmp, 'run.js'), tmp], capture_output=True, text=True, encoding='utf-8', timeout=300)
    if p.returncode != 0:
        sys.exit('node 실패: ' + p.stderr[-800:])
    JS = json.loads(p.stdout)

    nm = lambda s: str(s or '').replace(' ', '')
    num = lambda v: None if v is None else round(float(v), 4)

    def pyline(x):
        return dict(status=x['status'], name=x['name'], price=x['price'] if x['status'] == 'OK' else None, subtotal=x['subtotal'],
                    options=[[o['name'], o['status'], o['price'] if o['status'] == 'OK' else None] for o in x['options']])

    def same_line(a, b):
        return (a['status'] == b['status'] and nm(a['name']) == nm(b['name']) and num(a['price']) == num(b['price'])
                and num(a['subtotal']) == num(b['subtotal']) and len(a['options']) == len(b['options'])
                and all(x[1] == y[1] and nm(x[0]) == nm(y[0]) and num(x[2]) == num(y[2]) for x, y in zip(a['options'], b['options'])))

    def same_row(a, b):
        return (a['applicable'] == b['applicable'] and num(a['total']) == num(b['total']) and a['complete'] == b['complete']
                and len(a['lines']) == len(b['lines']) and all(same_line(x, y) for x, y in zip(a['lines'], b['lines'])))

    res, bad = {}, []
    # 대표 문항
    n = 0
    for c, j in zip(J['cases'], JS['cases']):
        py = pyline(qp.price_line(lk, c['input'], QTY, ''))
        if not same_line(py, j):
            n += 1; bad.append(('대표 문항', c['no'], c['input'], py, j))
    res['대표 문항'] = (len(J['cases']), n)
    # 구간 경계
    n = 0
    for e, j in zip(J['edges'], JS['edges']):
        if not (e['status'] == j['status'] and nm(e['name']) == nm(j['name']) and num(e['price']) == num(j['price'])):
            n += 1; bad.append(('구간 경계', e['key'], e['dia'], e, j))
    res['전체 구간 경계'] = (len(J['edges']), n)
    # 여러 줄 견적 — quote_row(지금) · 시트 JSON 둘 다
    HD = ['접수일시', '회사명', '담당자', '연락처', '이메일', '구분', '재질', '규격', '수량']
    n = n2 = 0
    for q, j in zip(J['quotes'], JS['quotes']):
        r = qp.quote_row(lk, HD, ['', '', '', '', '', q['category'], q['material'], q['spec'], q['qty']])
        py = dict(applicable=r['applicable'], total=r['total'], complete=r['complete'], lines=[pyline(x) for x in r['lines']])
        if not same_row(py, j):
            n += 1; bad.append(('여러 줄(quote_row)', q['spec'], q['qty'], py, j))
        sh_ok = (q['applicable'] == j['applicable'] and num(q['total']) == num(j['total']) and q['complete'] == j['complete']
                 and len(q['lines']) == len(j['lines'])
                 and all(x['status'] == y['status'] and num(x['price']) == num(y['price']) and num(x['subtotal']) == num(y['subtotal'])
                         for x, y in zip(q['lines'], j['lines'])))
        if not sh_ok:
            n2 += 1; bad.append(('여러 줄(시트)', q['spec'], q['qty'], q, j))
    res['여러 줄 견적(quote_row)'] = (len(J['quotes']), n)
    res['여러 줄 견적(시트)'] = (len(J['quotes']), n2)
    # 붙여넣기 경로
    n = 0
    for q, j in zip(PASTE, JS['pastes']):
        r = qp.quote_row(lk, HD, ['', '', '', '', '', q['category'], q['material'], q['spec'], q['qty']])
        if q['material'] in ('SKD', '기타'):
            continue
        py = dict(applicable=True, total=r['total'], complete=r['complete'], lines=[pyline(x) for x in r['lines']])
        if not same_row(py, j):
            n += 1; bad.append(('붙여넣기', q['spec'], q['qty'], py, j))
    res['붙여넣기(「규격 / 수량」 줄)'] = (len([q for q in PASTE if q['material'] not in ('SKD', '기타')]), n)

    print(f"[quote_helper_check] {datetime.datetime.now(KST):%Y-%m-%d %H:%M} KST · {os.path.relpath(html, ROOT)}")
    print(f"  검수 문항 기준: {J['meta']['pricelist']} 「{J['meta']['sheet']}」 · {J['meta']['js_check']}")
    for k, (t, b) in res.items():
        print(f'  {k}: {t}건 · 불일치 {b}')
    for b in bad[:20]:
        print('  ✗', json.dumps(b, ensure_ascii=False, default=str)[:400])
    json.dump(dict(result={k: dict(건수=t, 불일치=b) for k, (t, b) in res.items()}, mismatches=bad),
              open(os.path.join(out, '대조결과.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    return sum(b for _, b in res.values())


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(1 if main() else 0)
