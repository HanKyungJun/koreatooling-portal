"""재연마 정가 조회 — 해석 · 조회 로직 (Python 판, 2026-10-29 Cowork)

scripts/price_lookup_core.js(웹 위젯)와 같은 규칙을 Python 으로 옮긴 것. 데이터는 price_data.json
(scripts/price_lookup.py --export-json 결과 — 정가만, 할인율 · 거래처 단가 없음)을 읽는다.

    core = PriceCore('price_data.json')
    core.answer('10파이 2날 볼 고경도')  → {'query', 'q', 'rows': [{'name', 'status', 'price', 'src'}]}
    core.price_one(2, '드릴', 6.0, '초경', '밑날', '비코팅')

status 가 OK 가 아니면 price 는 None. 드릴은 정가표 구간 안만 금액(표 밖은 ERP 옛 정가가 남아 있어 「담당자 확인」).
"""
import json
import re

BLOCK_SHAPES = ['평', '볼', '코너', '라핑평', '라핑볼', '라핑코너', '리머']
SHAPES = [(r'라핑\s*(?:볼|ball)', '라핑볼'), (r'라핑\s*(?:코너|cr|레디우스|radius)', '라핑코너'),
          (r'라핑\s*(?:평|플랫|flat|스퀘어|square)?', '라핑평'),
          (r'테이퍼\s*드릴', '테이퍼드릴'), (r'테이퍼\s*(?:볼|ball)', '테이퍼볼'), (r'테이퍼\s*(?:코너|cr)', '테이퍼코너'),
          (r'테이퍼\s*(?:평|플랫|flat)?', '테이퍼평'), (r'스[탭텝]\s*드릴', '스탭드릴'),
          (r'리머|reamer', '리머'), (r'드릴|drill', '드릴'), (r'챔퍼|면취|chamfer', '챔퍼'), (r'카운터\s*보[어아]', '카운터보어'),
          (r'카운터\s*싱크', '카운터싱크'),
          (r'코너\s*r?|레디우스|radius|\bcr\b|코너알', '코너'), (r'볼|ball|\bbe\b', '볼'), (r'평|플랫|flat|스퀘어|square|\bfe\b', '평')]
PARTS = [(r'밑\s*(?:옆날|외경|골수리)', '밑옆날'), (r'밑날\s*\+\s*외경|밑날외경', '밑옆날'), (r'골\s*수리', '골수리'),
         (r'밑날|선단|바닥날|엔드날|end', '밑날'), (r'옆날|외경|side', '옆날')]
COATS = [(r'비\s*코팅|무\s*코팅|노\s*코팅|코팅\s*(?:없|안|x)|non[\s-]*coat', '비코팅'), (r'고경도', '고경도코팅'),
         (r'일반\s*코팅|일반|코팅', '일반코팅')]
MATS = [(r'초경|카바이드|carbide|초경합금', '초경'), (r'hss|하이스|고속도강|하이스피드', 'HSS')]
BW = {'한': 1, '두': 2, '세': 3, '네': 4, '다섯': 5, '여섯': 6}
COAT_LABEL = {'비코팅': '비코팅', '일반코팅': '일반 코팅', '고경도코팅': '고경도 코팅'}
MERGE_PART = ('밑골수리', '밑옆날', '밑골수리날')


def g(x):
    """JS String(+(+x).toFixed(4)) 와 같은 숫자 표기 — 6 → '6', 6.80 → '6.8'."""
    s = '%.4f' % float(x)
    return s.rstrip('0').rstrip('.') if '.' in s else s


def _cut(t, m):
    return t[:m.start()] + ' ' + t[m.end():]


def std_name(b, s, d, m, p, c):
    return f'{b}날/{s}/{g(d)}mm/{m}/{p}/{COAT_LABEL.get(c, c)}'


def key(nm):
    p = [s.strip() for s in str(nm).split('/')]
    if len(p) < 6:
        return re.sub(r'\s+', '', str(nm)).lower()
    dm = re.match(r'^([\d.]+)', p[2])
    dia = g(dm.group(1)) if dm else p[2].lower()
    shape = '라핑평' if p[1] == '라핑' else p[1]
    part = p[4].replace(' ', '')
    if part in MERGE_PART:
        part = '밑옆날'
    return '/'.join([re.sub(r'\s+', '', p[0]), shape, dia, p[3].lower(), part, p[5].replace(' ', '')]).lower()


class PriceCore:
    def __init__(self, path):
        with open(path, encoding='utf-8') as f:
            self.data = json.load(f)
        self.conflict = set(self.data.get('conflict', []))
        self._open = None   # 2026-12-10 「N이상」 조합 집합(_band 에서 처음 쓸 때 만듦)
        self.path = path

    # ── 해석 ─────────────────────────────────────────
    def parse(self, text):
        t = ' ' + re.sub('[ØΦφ]', 'ø', str(text)).lower() + ' '
        t = re.sub(r'([가-힣])(\d)', r'\1 \2', t)
        q, assumed = {}, []
        if str(text).count('/') >= 5:
            p = [s.strip() for s in str(text).split('/')]
            b, d = re.match(r'^(\d+)', p[0]), re.match(r'^([\d.]+)', p[2])
            if b and d:
                q.update(blade=int(b.group(1)), shape='라핑평' if p[1] == '라핑' else p[1], dia=float(d.group(1)),
                         mat='HSS' if p[3].lower() == 'hss' else p[3], part=p[4], coat=p[5].replace(' ', ''))
                return self._finish(q, assumed)
        # 2026-10-30 전장 — 「L120」 「전장 120」 「전장 100 초과」(직경보다 먼저)
        lr = self.len_rule()
        lm = re.search(r'(?:\bl|전장|oal)\s*(\d{2,3}(?:\.\d+)?)\s*(?:mm)?\s*(초과|이상|이하|미만)?', t)
        if lm:
            L, w = float(lm.group(1)), lm.group(2) or ''
            if w in ('이하', '미만'):
                q['lclass'] = None
            elif L > lr['exlong_gt'] or (w == '초과' and L >= lr['exlong_gt']):
                q['lclass'] = 'exlong'
            elif L > lr['long_gt'] or (w == '초과' and L >= lr['long_gt']):
                q['lclass'] = 'long'
            else:
                q['lclass'] = None
            q['L'] = L
            t = _cut(t, lm)
        m = re.search(r'(?<![\d.])(\d{1,2})\s*(?:날|f\b|flute|fl\b|낭)', t) or re.search(r'(한|두|세|네|다섯|여섯)\s*날', t)
        if m:
            q['blade'] = int(m.group(1)) if m.group(1).isdigit() else BW[m.group(1)]
            t = _cut(t, m)
        rr = re.search(r'\br\s*(\d+(?:\.\d+)?)', t)
        if rr:
            q['r'] = float(rr.group(1)); t = _cut(t, rr)
        m = (re.search(r'(?:ø|파이|phi|\bd)\s*(\d+(?:\.\d+)?)', t) or re.search(r'(\d+(?:\.\d+)?)\s*(?:mm|파이|ø|phi)', t)
             or re.search(r'(\d+(?:\.\d+)?)', t))
        if m:
            q['dia'] = float(m.group(1)); t = _cut(t, m)
        for s in self.data.get('extra_shapes', []):
            if s.lower() in t:
                q['shape'] = s; break
        for pats, k in ((SHAPES, 'shape'), (PARTS, 'part'), (COATS, 'coat'), (MATS, 'mat')):
            if k in q:
                continue
            for rx, v in pats:
                if re.search(rx, t):
                    q[k] = v; break
        if 'shape' not in q and q.get('r') is not None:
            q['shape'] = '코너'
        return self._finish(q, assumed)

    @staticmethod
    def _finish(q, assumed):
        if not q.get('mat'):
            q['mat'] = '초경'; assumed.append('재질 = 초경(입력 없음)')
        if not q.get('part'):
            q['part'] = '밑날'; assumed.append('가공부 = 밑날(입력 없음)')
        q['missing'] = [k for k in ('shape', 'dia') if q.get(k) is None]
        q['assumed'] = assumed
        return q

    # ── 조회 ─────────────────────────────────────────
    def _band(self, runs, d, k=None):
        st = self.data['step']
        for a, b, v in runs:
            if a - st + 1e-9 < d <= b + 1e-9:
                return v
        if not runs or not d > runs[-1][1]:
            return None
        # 2026-12-10(decisions 2026-12-10 (3)): 데이터 open 목록(정가표 마지막 칸 「N이상」 조합 — price_lookup.py 판정)에 있는 조합만 상한 없음.
        #   「N이하」로 끝나는 조합은 마지막 칸 상한에서 끝. open 필드가 없는 옛 데이터는 아래 옛 규칙
        op = self.data.get('open')
        if isinstance(op, list):
            if self._open is None:
                self._open = set(op)
            return runs[-1][2] if k in self._open else None
        # ~~2026-10-30: 마지막 구간이 내보낸 범위 끝(dmax)까지 이어지면 「N이상」~~ — 「60이하」도 열림으로 읽던 규칙(옛 데이터 하위 호환용으로만 남김)
        dm = self.data.get('dmax')
        if dm and runs[-1][1] >= dm - 1e-9:
            return runs[-1][2]
        return None

    def calc(self, b, s, d, m, p, c):
        pk = '밑옆날' if p in MERGE_PART else p
        combos = self.data['combos']
        if s == '드릴':
            if pk != '밑날' or b != 2:
                return None
            k = '|'.join([m, '드릴', '밑날', c, '2'])
            r = combos.get(k)
            return self._band(r, d, k) if r else None
        if s not in BLOCK_SHAPES:
            return None
        k = '|'.join([m, s, pk, c, '2' if b == 2 else '4'])
        r = combos.get(k)
        return self._band(r, d, k) if r else None

    def nearest(self, k):
        p = k.split('/')
        if len(p) < 6:
            return ''
        d, c = float(p[2]), []
        for kk in self.data['registered']:
            qq = kk.split('/')
            if len(qq) >= 6 and qq[0] == p[0] and qq[1] == p[1] and qq[3:] == p[3:]:
                try:
                    c.append((abs(float(qq[2]) - d), float(qq[2])))
                except ValueError:
                    pass
        return ' · '.join('Ø' + g(x[1]) for x in sorted(c, key=lambda x: x[0])[:2])

    def price_one(self, b, s, d, m, p, c):
        name = std_name(b, s, d, m, p, c)
        k = key(name)
        calc = self.calc(b, s, d, m, p, c)
        reg = self.data['registered'].get(k)
        if s == '리머' and '고경도' in str(c):   # 2026-10-30: 정가표 리머 블록에 고경도 칸 없음(한경준님 「확인 필요」)
            return dict(name=name, status='확인 필요', price=None, src='리머 고경도 코팅은 정가표에 가격 칸 없음 — 담당자 확인')
        if k in self.conflict:
            return dict(name=name, status='확인 필요', price=None, src='사업장 파일끼리 등록 정가가 다름')
        if calc is not None and reg is not None and abs(calc - reg) > 0.5:
            return dict(name=name, status='확인 필요', price=None, src='정가표 계산값과 등록 정가가 다름')
        if calc is not None:
            return dict(name=name, status='OK', price=calc, src=self.data['sheet'] + (' · 등록 품목' if reg is not None else ' · 미등록 규격'))
        if reg is not None:
            if s == '드릴':   # 정가표 드릴 구간 밖(초경 20 mm 초과 · 밑날 외 등) — ERP 옛 정가 (한경준님 10-29: 20 초과 가격표 없음)
                return dict(name=name, status='확인 필요', price=None, src='정가표 드릴 구간 밖(가격표 없음 · 보류) — 담당자 확인')   # 2026-10-30: 옛 ERP 금액 표시 안 함(프로젝트 지식과 같게)
            return dict(name=name, status='OK', price=reg, src='등록 품목 정가')
        n = self.nearest(k)
        return dict(name=name, status='없음', price=None, src='정가표·등록 품목에 없음 — 담당자 확인' + (f' (가까운 등록 규격: {n})' if n else ''))

    def answer(self, text):
        q = self.parse(text)
        res = dict(query=text, q=q, rows=[])
        if q['missing']:
            return res
        bl = [q['blade']] if q.get('blade') else [2, 4]
        co = [q['coat']] if q.get('coat') else ['비코팅', '일반코팅', '고경도코팅']
        if not q.get('blade'):
            q['assumed'].append('날수 입력 없음 → 2날 · 4날(3날 이상 같은 값) 모두 표시')
        if not q.get('coat'):
            q['assumed'].append('코팅 입력 없음 → 세 가지 모두 표시')
        for b in bl:
            for c in co:
                res['rows'].append(self.apply_length(self.price_one(b, q['shape'], q['dia'], q['mat'], q['part'], c),
                                                     q['mat'], q['shape'], q['part'], q.get('lclass')))
        return res

    # ── 2026-10-30 전장 할증(decisions 2026-10-30 (10) · (11)) — 외경 · 옆날 · 골수리 · OK 줄만 ──
    def len_rule(self):
        return self.data.get('length_rule') or dict(long_gt=100.0, exlong_gt=150.0, parts=['옆날', '밑옆날', '골수리'],
                                                    factor={'초경': [1.2, 1.5], '초경라핑': [1.5, 2.0], 'HSS': [1.5, 2.0]})

    def len_factors(self, m, s):
        return self.len_rule()['factor']['HSS' if m == 'HSS' else ('초경라핑' if str(s).startswith('라핑') else '초경')]

    def apply_length(self, r, m, s, p, lc):
        lr = self.len_rule()
        if r.get('status') != 'OK' or r.get('price') is None or p not in lr['parts'] or s == '드릴':
            return r
        a, b = self.len_factors(m, s)
        r = dict(r)
        if lc in ('long', 'exlong'):
            f = a if lc == 'long' else b
            lab = '전장 100 mm 초과' if lc == 'long' else '전장 150 mm 초과'
            r.update(base_price=r['price'], price=int(r['price'] * f + 0.5), length=lab,
                     src=r['src'] + f' · {lab} 할증 ×{f:g} — 입고 때 실제 전장 확인')
        else:
            r['src'] = r['src'] + f' · 전장 100 mm 초과 ×{a:g} · 150 mm 초과 ×{b:g} 할증 — 입고 때 확인 후 다시 안내'
        return r


if __name__ == '__main__':   # 명령줄 시험: python price_core.py price_data.json "10파이 2날 볼"
    import sys
    core = PriceCore(sys.argv[1])
    for text in sys.argv[2:]:
        r = core.answer(text)
        print(text, '→', r['q'].get('missing') or '', [(x['name'], x['status'], x['price']) for x in r['rows']])
