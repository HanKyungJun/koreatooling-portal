# -*- coding: utf-8 -*-
"""카톡 봇 Worker 묶기 (2026-12-11 Cowork) — 정가 데이터 · 엔진 · 스킬을 한 폴더로.

정가 데이터는 시범판 견적 응답 도우미 html 안의 PRICE_DATA 를 그대로 꺼내 쓴다(같은 판 보장 — 지문을 찍음).
결과: outputs/kakao_bot/ (worker.js · kakao_skill.js · wrangler.toml) — outputs/ 는 git 제외(정가 데이터 공개 범위 확인 전).
사용: python scripts/kakao_bot/build_kakao_worker.py [견적응답도우미.html 경로]
"""
import hashlib, os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'outputs', '시범배포_20261210', '견적응답도우미_시범', '견적응답도우미.html')
OUT = os.path.join(ROOT, 'outputs', 'kakao_bot')

html = open(SRC, encoding='utf-8').read()
m = re.search(r'window\.PRICE_DATA=(.*?);</script>', html, re.S)
if not m:
    sys.exit('PRICE_DATA 를 못 찾음: ' + SRC)
data = m.group(1)
D = json.loads(data)                      # 깨졌으면 여기서 멈춤
core = open(os.path.join(ROOT, 'scripts', 'price_lookup_core.js'), encoding='utf-8').read()
qh = open(os.path.join(ROOT, 'scripts', 'quote_helper_core.js'), encoding='utf-8').read()
os.makedirs(OUT, exist_ok=True)
pre = ('/* 자동 생성 — build_kakao_worker.py. 정가표 ' + D.get('pricelist', '?') + ' · 원본 html sha256 '
       + hashlib.sha256(open(SRC, 'rb').read()).hexdigest()[:12] + ' */\n'
       'globalThis.PRICE_DATA = ' + data + ';\n' + core + '\n' + qh + '\n'
       '/* 시작 때 한 번 데워 둠 — 등록 품목 묶음(nearest)을 요청 CPU 시간 밖에서 만든다 */\n'
       "globalThis.QuoteHelper.quotePaste('HSS 4날 평 61파이 비코팅 / 1\\n드릴 8.5 / 1');\n")
entry = open(os.path.join(HERE, 'worker_entry.js'), encoding='utf-8').read()
with open(os.path.join(OUT, 'engine.js'), 'w', encoding='utf-8') as f:
    f.write(pre)
with open(os.path.join(OUT, 'worker.js'), 'w', encoding='utf-8') as f:
    f.write("import './engine.js';\n" + entry)
for js in ('kakao_skill.js', 'usage_log.js'):          # usage_log = 직원 사용 기록(2026-12-24 (12))
    shutil.copy2(os.path.join(HERE, js), os.path.join(OUT, js))
# 2026-12-24: 이미 넣어 둔 KV 연결([[kv_namespaces]]) · 사용 기록 저장소([[d1_databases]])는 다시 묶어도 남긴다 — 지우면 봇이 출하 자료를 못 읽음
TOML = os.path.join(OUT, 'wrangler.toml')
old = open(TOML, encoding='utf-8').read() if os.path.exists(TOML) else ''
kv = '\n'.join(x.strip() for x in re.findall(r'\[\[(?:kv_namespaces|d1_databases)\]\][^\[]*', old))
with open(TOML, 'w', encoding='utf-8') as f:
    f.write('name = "regrind-quote-bot"\nmain = "worker.js"\ncompatibility_date = "2026-12-01"\n'
            '# 비밀 값은 여기 쓰지 않음: npx wrangler secret put SKILL_PATH / ALLOWED_USERS\n' + (kv + '\n' if kv else ''))
print('묶음:', OUT, '· 정가표', D.get('pricelist'), '· engine.js', f"{os.path.getsize(os.path.join(OUT, 'engine.js')):,} B")
