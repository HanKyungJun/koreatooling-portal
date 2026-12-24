# -*- coding: utf-8 -*-
"""카톡 봇 명단 올리기 (2026-12-11 Cowork) — 엑셀 명단 → Cloudflare 비밀 값 ALLOWED_USERS · CUSTOMERS

명단 파일: private_local/kakao_bot_명단.xlsx(git 제외 — 사람 이름 · 카톡 번호) 시트 「명단」
  구분(직원 · 봇테스트 · 거래처) · 이름 · 카톡 번호 · 거래처 코드 · 사용(O/X) · 등록일 · 메모
  - 직원 · 봇테스트 + 사용 O → ALLOWED_USERS(쉼표)
  - 거래처 + 사용 O + 거래처 코드 → CUSTOMERS(「번호=코드1|코드2;…」, decisions 2026-12-11 (5)) — 영업 확인 뒤에만 넣는다
비밀 값은 넣을 때마다 통째로 바뀐다 → 이 스크립트가 엑셀 전체로 매번 다시 만든다(빠뜨림 없음).
사용(PC · PowerShell): python scripts\\kakao_bot\\sync_users.py          → 확인 후 올림
                      python scripts\\kakao_bot\\sync_users.py --dry-run → 올리지 않고 확인만
"""
import os, re, shutil, subprocess, sys
import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
XLSX = os.path.join(ROOT, 'private_local', 'kakao_bot_명단.xlsx')
BOT = os.path.join(ROOT, 'outputs', 'kakao_bot')      # wrangler.toml 있는 곳
KEY = re.compile(r'^[0-9A-Za-z_-]{20,80}$')           # 카톡 봇 사용자 번호(botUserKey, 최대 70자)
CODE = re.compile(r'^\d{6}$')                          # 거래처 코드 6자리

NOKEY = []

def mask(k):
    return k[:6] + '…' + k[-4:]

def read(path):
    ws = openpyxl.load_workbook(path, data_only=True)['명단']
    head = [str(c.value or '').strip() for c in ws[1]]
    need = ['구분', '이름', '카톡 번호', '거래처 코드', '사용']
    miss = [h for h in need if h not in head]
    if miss:
        sys.exit(f'명단 시트 첫 줄에 칸이 없음: {miss}')
    ix = {h: head.index(h) for h in need}
    staff, cust, err, seen = [], {}, [], set()
    for n, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        g = lambda h: str(row[ix[h]] if ix[h] < len(row) and row[ix[h]] is not None else '').strip()
        kind, name, key, codes, use = g('구분'), g('이름'), g('카톡 번호'), g('거래처 코드'), g('사용').upper()
        if not (kind or key):
            continue
        if use not in ('O', 'Y', 'X', 'N', ''):
            err.append(f'{n}행 사용 칸 「{use}」 — O 또는 X'); continue
        if use in ('X', 'N'):
            continue
        if not key:
            NOKEY.append(f'{n}행 {name or kind}')        # 번호 아직 없음 — 빼고 올라가므로 알림(2026-12-24)
            continue
        if not KEY.match(key):
            err.append(f'{n}행 카톡 번호 모양이 이상함(띄어쓰기 · 줄바꿈 · 글자 수 확인) — {name}'); continue
        if key in seen:
            err.append(f'{n}행 같은 번호가 위에 또 있음 — {name}'); continue
        seen.add(key)
        if kind in ('직원', '봇테스트'):
            staff.append((key, name, kind))
        elif kind == '거래처':
            cs = [c.strip() for c in codes.replace(',', '|').split('|') if c.strip()]
            bad = [c for c in cs if not CODE.match(c)]
            if not cs or bad:
                err.append(f'{n}행 거래처 코드가 없거나 6자리가 아님 {bad} — {name}'); continue
            cust[key] = (cs, name)
        else:
            err.append(f'{n}행 구분 「{kind}」 — 직원 · 봇테스트 · 거래처 중 하나')
    return staff, cust, err

def put(name, value, wrangler):
    r = subprocess.run(wrangler + ['secret', 'put', name], input=value + '\n', text=True, cwd=BOT)
    return r.returncode == 0

def main():
    dry = '--dry-run' in sys.argv
    path = next((a for a in sys.argv[1:] if a.endswith('.xlsx')), XLSX)
    staff, cust, err = read(path)
    print(f'명단: {path}')
    print(f'  직원 · 봇테스트 {len(staff)}명')
    for k, nm, kd in staff:
        print(f'    - {nm or "(이름 없음)"} [{kd}] {mask(k)}')
    print(f'  승인 거래처 {len(cust)}명')
    for k, (cs, nm) in cust.items():
        print(f'    - {nm or "(이름 없음)"} {mask(k)} → 코드 {"|".join(cs)}')
    if err:
        print('\n⚠️ 고칠 곳(이 줄들은 빼고 올라감):'); [print('  ' + e) for e in err]
    if NOKEY:
        print('\n⚠️ 카톡 번호가 빈 줄 — 올리면 이 사람은 봇을 못 씁니다: ' + ' · '.join(NOKEY))
        print('   (본인이 봇에 「내 번호」라고 보내면 번호가 나옵니다)')
    if not staff:
        sys.exit('\n직원 · 봇테스트가 0명 — 올리면 아무도 못 씀. 엑셀을 확인하세요.')
    allowed = ','.join(k for k, _, _ in staff)
    customers = ';'.join(f'{k}={"|".join(cs)}' for k, (cs, _) in cust.items())
    if dry:
        print('\n(--dry-run) 올리지 않음.'); return
    if input('\n이대로 서버에 올릴까요? (y 입력 후 Enter) ').strip().lower() != 'y':
        print('취소'); return
    w = os.environ.get('KAKAO_BOT_WRANGLER')           # 시험용 바꿔치기
    wrangler = w.split() if w else [shutil.which('npx.cmd') or shutil.which('npx') or 'npx', 'wrangler']
    ok = put('ALLOWED_USERS', allowed, wrangler)
    if customers:
        ok = put('CUSTOMERS', customers, wrangler) and ok
    else:
        print('승인 거래처 0명 — CUSTOMERS 는 그대로 둠(아직 안 씀)')
    print('\n✅ 올림 끝 — 봇테스트에 견적 한 줄 보내 확인하세요.' if ok else '\n⛔ 올리기 실패 — 위 메시지 확인(로그인 · 폴더)')

if __name__ == '__main__':
    main()
