# -*- coding: utf-8 -*-
"""카톡 봇 사용 기록 저장소 만들기 — 처음 한 번 (2026-12-24 Cowork, decisions 2026-12-24 (12))

하는 일: ① Cloudflare D1 저장소 kakao-bot-usage 만들기(이미 있으면 그대로) ② outputs/kakao_bot/wrangler.toml 에 연결 추가 ③ 표 만들기
여러 번 돌려도 된다(있는 기록은 지우지 않음). 봇 코드는 올리지 않는다 — 끝나면 나오는 deploy 명령을 따로 실행.
사용(PC · PowerShell): python scripts\\kakao_bot\\setup_usage.py
"""
import os, re, sys
from usage_db import BIND, BOT, DB, LOCAL, parse, query, wrangler

def find():
    rc, out, err = wrangler('d1', 'list', '--json')
    data = parse(out) if rc == 0 else None
    if data is None:
        sys.exit('⛔ 저장소 목록을 못 읽음 — 로그인을 확인하세요(npx.cmd wrangler login)\n' + (err or out)[-500:])
    return next((d['uuid'] for d in data if d.get('name') == DB), None)

def connect(uid):
    p = os.path.join(BOT, 'wrangler.toml')
    with open(p, encoding='utf-8') as f:
        t = f.read()
    t = re.sub(r'\[\[d1_databases\]\][^\[]*', '', t).rstrip() + f'\n[[d1_databases]]\nbinding = "{BIND}"\ndatabase_name = "{DB}"\ndatabase_id = "{uid}"\n'
    with open(p, 'w', encoding='utf-8') as f:
        f.write(t)

def main():
    if LOCAL:
        uid = '00000000-0000-0000-0000-000000000000'
    else:
        uid = find()
        if uid:
            print('1) 저장소가 이미 있음 — 그대로 씀')
        else:
            rc, out, err = wrangler('d1', 'create', DB, '--location', 'apac')
            uid = find()                               # 만든 결과는 목록에서 다시 확인
            if not uid:
                sys.exit('⛔ 저장소 만들기 실패\n' + (err or out)[-500:])
            print('1) 저장소 만듦')
    connect(uid)
    print('2) wrangler.toml 에 연결함')
    _, e = query('CREATE TABLE IF NOT EXISTS use_log (id INTEGER PRIMARY KEY, at TEXT NOT NULL, uid TEXT NOT NULL, menu TEXT NOT NULL, found INTEGER NOT NULL)')
    if e:
        sys.exit('⛔ 표 만들기 실패\n' + e)
    rows, e = query('SELECT COUNT(*) AS n FROM use_log')
    if e:
        sys.exit('⛔ 표 확인 실패\n' + e)
    print(f"3) 표 확인 — 지금 기록 {rows[0]['n']}줄")
    print('\n✅ 끝. 다음은 봇 올리기: cd outputs\\kakao_bot → npx.cmd wrangler deploy')

if __name__ == '__main__':
    main()
