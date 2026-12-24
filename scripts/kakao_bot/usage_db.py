# -*- coding: utf-8 -*-
"""카톡 봇 사용 기록 저장소(Cloudflare D1) 공통 — wrangler 부르기 · 저장소 이름 (2026-12-24 Cowork)

비밀 값을 쓰지 않는다. 로그인은 이 PC 의 wrangler 로그인(npx.cmd wrangler login)을 쓴다.
시험용: 환경 변수 KAKAO_BOT_WRANGLER = wrangler 바꿔치기 · KAKAO_BOT_LOCAL=1 = 서버 대신 PC 안 저장소
"""
import json, os, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOT = os.environ.get('KAKAO_BOT_DIR') or os.path.join(ROOT, 'outputs', 'kakao_bot')   # wrangler.toml 있는 곳
DB, BIND = 'kakao-bot-usage', 'USE'
LOCAL = os.environ.get('KAKAO_BOT_LOCAL') == '1'

def wrangler(*args, timeout=180):
    w = os.environ.get('KAKAO_BOT_WRANGLER')
    base = w.split() if w else ['npx.cmd' if os.name == 'nt' else 'npx', '--yes', 'wrangler@4.177.0']   # erp/kakao_upload.py 와 같은 판
    env = dict(os.environ, NO_COLOR='1')
    try:
        r = subprocess.run(base + list(args), cwd=BOT, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    except (subprocess.TimeoutExpired, OSError) as e:
        return 99, '', f'{type(e).__name__}: {e}'
    return r.returncode, r.stdout.decode('utf-8', 'replace'), r.stderr.decode('utf-8', 'replace')

def parse(out):
    """앞에 안내 글이 섞여 나와도 JSON 배열만 읽는다"""
    dec = json.JSONDecoder()
    for i, c in enumerate(out):
        if c == '[':
            try:
                return dec.raw_decode(out[i:])[0]
            except ValueError:
                continue
    return None

def query(sql):
    """→ (줄 목록, 오류 글). 줄은 dict"""
    rc, out, err = wrangler('d1', 'execute', DB, '--local' if LOCAL else '--remote', '--json', '--command', sql)
    data = parse(out) if rc == 0 else None
    if data is None:
        return None, (err or out).strip()[-600:]
    return data[0].get('results', []), None
