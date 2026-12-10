#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""견적 응답 도우미 — 사내 화면 HTML 한 장 만들기 (2026-12-10 Code, 코드 카드 quote-helper-2026-12-10 · decisions 2026-12-10 (1))

영업지원이 고객 견적 문의(줄마다 「규격 / 수량」)를 붙여 넣으면 줄별 판정 · 공표 정가 · 소계 · 합계 · 답장 문구를 바로 얻는다.
  데이터 = price_lookup.py --export-web 의 price-data.js(정가만 — 할인율 · 거래처 단가 없음)
  엔진   = price_lookup_core.js(웹 엔진) + quote_helper_core.js(quote_price.py 의 여러 줄 판정을 옮긴 것)
  → 파일 하나 outputs\quote_helper_YYYYMMDD\견적응답도우미.html (외부 라이브러리 · 네트워크 없음)
규칙: wiki/standards/재연마-견적-판정-명세.md §3 · §4 · §5. OK 줄만 금액, 나머지는 「확인 후 따로 안내」.

실행: python scripts\build_quote_helper.py [출력 폴더]
대조: python scripts\quote_helper_check.py   (검수 문항 전부를 이 HTML 의 엔진(node) ↔ quote_price.py 로)
하지 않는 것: 공개 웹 게시 · 사내 공유폴더 · 현황판 폴더 복사(시범 판정 뒤) · 정가표 원본 수정
"""
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
KST = datetime.timezone(datetime.timedelta(hours=9))
today = datetime.datetime.now(KST).strftime('%Y%m%d')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'outputs', f'quote_helper_{today}')
HTML_NAME = '견적응답도우미.html'

TPL = r'''<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>견적 응답 도우미 — 시범판</title>
<style>
:root{--ink:#231f20;--lav:#e4e0f0;--lav2:#d7d2e9;--org:#e8581c;--cream:#fffbe5;--line:#d9d6df;--sub:#5f5a66;--bg:#f7f6fa}
*{box-sizing:border-box}body{margin:0;font-family:"Malgun Gothic","맑은 고딕",sans-serif;color:var(--ink);background:var(--bg);font-size:14px}
.num{font-family:Arial,sans-serif}
header{background:var(--ink);color:#fff;padding:14px 22px}
header h1{margin:0;font-size:20px}header h1 b{color:var(--org);margin-right:6px}
header .meta{font-size:12px;color:#cfcad6;margin-top:6px;line-height:1.6}header .meta b{color:#fff}
main{max-width:1150px;margin:0 auto;padding:16px 18px 40px}
.warn{background:var(--cream);border:1px solid var(--ink);padding:8px 12px;margin:0 0 12px;border-radius:4px;font-size:13px}
h2{font-size:15px;margin:18px 0 8px;border-left:4px solid var(--ink);padding-left:8px}
textarea{width:100%;font-family:inherit;font-size:14px;padding:10px;border:1px solid var(--ink);border-radius:6px;line-height:1.6}
#q{height:150px}#reply{height:260px;background:#fff}
.btns{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}
button{font-family:inherit;font-size:13px;padding:7px 14px;border-radius:6px;border:1px solid var(--ink);background:#fff;cursor:pointer}
button.main{background:var(--ink);color:#fff}button:hover{outline:2px solid var(--lav2)}
.hint{font-size:12px;color:var(--sub)}
table{border-collapse:collapse;width:100%;background:#fff}
th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{background:var(--lav);font-size:12px;white-space:nowrap}td.r{text-align:right;white-space:nowrap}
.chip{display:inline-block;padding:2px 8px;border-radius:10px;font-size:12px;white-space:nowrap;border:1px solid var(--ink)}
.s-OK{background:var(--ink);color:#fff}.s-코팅확인{background:var(--lav)}.s-확인필요{background:var(--cream)}
.s-정보부족{background:#fff;border-style:dashed}.s-대상아님{background:#fff;color:var(--sub);border-color:var(--sub)}
td.note{font-size:12px;color:var(--sub);max-width:320px}.opt{font-size:12px;line-height:1.6}
tfoot td{font-weight:bold;background:var(--bg)}.part{color:var(--org)}
#copied{font-size:12px;color:var(--org);margin-left:6px}
footer{font-size:12px;color:var(--sub);margin-top:18px;line-height:1.7}
@media (max-width:720px){main{padding:12px 10px 32px}header{padding:12px 14px}header h1{font-size:18px}
 table thead{display:none}table,tbody,tr,td{display:block;width:100%}tr{border-bottom:1px solid var(--line);padding:4px 8px}
 td{border:0;padding:2px 0;display:flex;justify-content:space-between;gap:10px;text-align:right}td::before{content:attr(data-l);color:var(--sub);font-size:12px;text-align:left;flex:none}
 tfoot td::before{content:""}td.note{max-width:none}}
</style></head><body>
<header><h1><b>▶</b>견적 응답 도우미 <span style="font-weight:normal;font-size:14px">— 시범판 · 사내 전용</span></h1>
<div class="meta" id="meta"></div></header>
<main>
<div class="warn"><b>공표 정가만 씁니다</b>(할인 적용 전 · 부가세 별도 · 개당 — 마이다스몰 재연마 신청 화면과 같은 판). 할인율 · 거래처 단가는 없습니다. 판정이 <b>OK</b> 인 줄만 금액이 나가고, 나머지는 답장에 「확인 후 따로 안내」로 들어갑니다. 아래 표의 후보 금액은 사내 참고용이며 답장에는 넣지 않습니다.</div>
<h2>1. 고객 문의 붙여넣기</h2>
<textarea id="q" placeholder="줄마다 「규격 / 수량」 — 예)&#10;Ø10 2날 볼 고경도 / 5&#10;6 4날 평 / 3&#10;초경 드릴 22mm 2날 비코팅 / 1"></textarea>
<div class="btns"><button class="main" id="go">판정하기</button><button id="ex">예시 넣기</button><button id="clr">지우기</button>
<span class="hint">규격과 수량 사이는 「 / 」(띄어쓰기 + / + 띄어쓰기) 또는 탭(엑셀에서 두 칸 복사). 「2날/볼/10mm/…」처럼 붙은 / 는 규격으로 읽습니다. 수량 뒤 「개」는 빼고 읽습니다.</span></div>
<h2>2. 줄별 판정</h2>
<table><thead><tr><th>#</th><th>문의 줄</th><th>판정</th><th>품목명</th><th>정가(개당)</th><th>수량</th><th>소계</th><th>메모 · 후보(사내 참고)</th></tr></thead>
<tbody id="rows"><tr><td colspan="8" class="hint">문의를 붙여 넣고 「판정하기」를 누르세요.</td></tr></tbody><tfoot id="tot"></tfoot></table>
<h2>3. 답장 문구 <button id="copy" style="margin-left:8px">답장 복사</button><span id="copied"></span></h2>
<textarea id="reply" readonly></textarea>
<footer id="foot"></footer>
</main>
<script id="price-data">window.PRICE_DATA=__DATA__;</script>
<script id="price-core">__CORE__</script>
<script id="quote-core">__QUOTE__</script>
<script>
const D = window.PRICE_DATA, M = __META__;
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const won = v => v == null ? '' : Math.round(v).toLocaleString('ko-KR') + '원';
const nq = q => q == null ? '' : (Number.isInteger(q) ? q : +q.toFixed(3)).toLocaleString('ko-KR');
$('meta').innerHTML = `정가표 기준 판 <b>${esc(M.pricelist)}</b> 「${esc(M.sheet)}」 · 파일 저장 ${esc(M.pricelist_saved)} KST`
  + (M.effective ? ` · 적용일 <b>${esc(M.effective)}</b>` : '')
  + `<br>등록 정가(정가표 블록 없는 형상): ${esc(M.master)} · 정가 데이터 만든 시각 ${esc(D.made)} · 화면 만든 시각 ${esc(M.built)}`
  + (M.missing.length ? `<br><b>⚠️ 정가표에서 못 찾은 블록 ${M.missing.length}개</b> — 그 규격은 「확인 필요」 · 「정보 부족」: ${esc(M.missing.join(' · '))}` : '');
const EX = 'Ø10 2날 볼 고경도 / 5\n6 4날 평 / 3\n초경 드릴 22mm 2날 비코팅 / 1';
const WHY = {'코팅 확인': '코팅 종류 확인 필요', '정보 부족': '형상 · 직경 확인 필요', '대상 아님': '정가표 대상이 아닌 공구', '확인 필요': ''};
let last = null;
function run(){
  const R = QuoteHelper.quotePaste($('q').value);
  last = R;
  const L = R.lines;
  $('rows').innerHTML = L.map((x, i) => `<tr><td class="num" data-l="#">${i + 1}</td><td data-l="문의 줄">${esc(x.raw.trim())}</td>
    <td data-l="판정"><span class="chip s-${x.status.replace(/ /g, '')}">${x.status}</span></td><td data-l="품목명">${esc(x.name)}</td>
    <td class="r num" data-l="정가(개당)">${x.status === 'OK' ? won(x.price) : ''}</td><td class="r num" data-l="수량">${nq(x.qty)}</td>
    <td class="r num" data-l="소계">${won(x.subtotal)}</td>
    <td class="note" data-l="메모 · 후보">${esc(x.note)}${x.status === 'OK' && x.src ? (x.note ? ' · ' : '') + esc(x.src) : ''}${x.options.length ? '<div class="opt">' + x.options.map(o => `${esc(o.name)} — ${o.status === 'OK' ? won(o.price) : esc(o.status)}`).join('<br>') + '</div>' : ''}</td></tr>`).join('')
    || '<tr><td colspan="8" class="hint">읽은 줄이 없습니다.</td></tr>';
  const nOK = L.filter(x => x.status === 'OK' && x.subtotal != null).length;
  $('tot').innerHTML = L.length ? `<tr><td colspan="6" data-l="">${R.complete ? '합계' : `<span class="part">일부 합계</span> — OK ${nOK}줄만(전체 ${L.length}줄)`}</td><td class="r num" data-l="합계">${won(R.total) || '—'}</td><td></td></tr>` : '';
  $('reply').value = reply(R);
  $('copied').textContent = '';
}
function reply(R){
  const L = R.lines;
  if (!L.length) return '';
  const out = ['안녕하세요. 문의하신 재연마 예상 금액을 안내드립니다.', ''];
  let len = false;
  L.forEach((x, i) => {
    const head = `${i + 1}) ${x.spec}${x.qty != null ? ` — ${nq(x.qty)}개` : ''}`;
    if (x.status === 'OK') {
      out.push(head);
      out.push(`   ${x.name} · 개당 ${won(x.price)}` + (x.subtotal != null ? ` × ${nq(x.qty)}개 = ${won(x.subtotal)}` : ' (수량 확인 후 금액 안내)'));
      if (/할증/.test(x.src || '')) { len = true; }
    } else {
      out.push(head);
      out.push(`   확인 후 따로 안내드리겠습니다.${WHY[x.status] ? ` (${WHY[x.status]})` : ''}`);
    }
  });
  out.push('');
  const ok = L.filter(x => x.status === 'OK' && x.subtotal != null);
  if (ok.length) {
    out.push(R.complete ? `예상 합계: ${won(R.total)}` : `예상 합계(금액 안내한 ${ok.map(x => L.indexOf(x) + 1).join(' · ')}번 줄만): ${won(R.total)} — 나머지 줄은 확인 후 더해 안내드리겠습니다.`);
  }
  if (len) out.push('※ 외경 · 옆날 작업은 전장 100 mm 초과 공구에 할증이 붙습니다 — 입고 때 확인 후 다시 안내드리겠습니다.');
  out.push('※ 공표 정가 기준 예상 금액(할인 적용 전 · 부가세 별도)이며 실제 견적은 담당자 확인 뒤 안내드립니다.');
  return out.join('\n');
}
async function copy(){
  const t = $('reply').value;
  if (!t) return;
  try { await navigator.clipboard.writeText(t); $('copied').textContent = '복사했습니다'; }
  catch (e) { $('reply').select(); const ok = document.execCommand('copy'); $('copied').textContent = ok ? '복사했습니다' : '복사 안 됨 — 글을 직접 선택해 복사하세요'; }
}
$('go').onclick = run; $('ex').onclick = () => { $('q').value = EX; run(); }; $('clr').onclick = () => { $('q').value = ''; run(); };
$('copy').onclick = copy;
$('q').addEventListener('keydown', e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) run(); });
$('foot').innerHTML = `· 판정 규칙: ${esc(M.rule)} — 엔진은 정가 조회 · 쇼핑몰 위젯과 같은 것(price_lookup_core.js) + 여러 줄 판정(quote_price.py 를 옮긴 quote_helper_core.js).`
  + `<br>· 판정: OK = 금액 하나로 정해짐 · 코팅 확인 = 코팅(또는 날수)을 안 적어 후보 여럿 · 확인 필요 = 정가표 계산값 ≠ 등록 정가 · 사업장끼리 다름 · 드릴 표 밖 등 · 정보 부족 = 형상 · 직경을 못 읽음 · 대상 아님 = SKD 등 정가표 없음.`
  + `<br>· 합계 = OK 줄 소계의 합. OK 아닌 줄이 있으면 「일부 합계」. 정가표 · ERP 등록 정가가 바뀌면 다시 만든다: python scripts\\build_quote_helper.py`;
</script></body></html>'''


def main():
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp()
    r = subprocess.run([sys.executable, os.path.join(HERE, 'price_lookup.py'), '--export-web', tmp, '--force'],
                       capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0:
        sys.exit('price_lookup.py --export-web 실패: ' + (r.stderr or r.stdout)[-500:])
    missing = []
    for ln in r.stdout.splitlines():
        m = re.match(r'⚠️ 정가표에서 못 찾은 블록 \d+개: (.*)', ln.strip())
        if m:
            missing = [x.strip() for x in m.group(1).split(' · ') if x.strip()]
    js = open(os.path.join(tmp, 'price-data.js'), encoding='utf-8').read()
    data = js[js.index('window.PRICE_DATA=') + len('window.PRICE_DATA='):].rstrip().rstrip(';')
    D = json.loads(data)
    pl_path = os.path.join(ROOT, 'raw', '단가표', D['pricelist'])
    saved = datetime.datetime.fromtimestamp(os.path.getmtime(pl_path), KST).strftime('%Y-%m-%d %H:%M') if os.path.exists(pl_path) else '확인 필요'
    eff = effective_date(pl_path)
    meta = dict(pricelist=D['pricelist'], sheet=D['sheet'], pricelist_saved=saved, effective=eff, master=D['master_src'],
                built=datetime.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST'), missing=missing,
                rule='wiki/standards/재연마-견적-판정-명세.md §3 · §4 · §5 · decisions 2026-12-10 (1)')
    core = open(os.path.join(HERE, 'price_lookup_core.js'), encoding='utf-8').read()
    qh = open(os.path.join(HERE, 'quote_helper_core.js'), encoding='utf-8').read()
    safe = lambda s: s.replace('</', '<\\/')
    html = (TPL.replace('__DATA__', safe(data)).replace('__CORE__', safe(core)).replace('__QUOTE__', safe(qh))
            .replace('__META__', safe(json.dumps(meta, ensure_ascii=False))))
    path = os.path.join(OUT, HTML_NAME)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'견적 응답 도우미: {path} ({os.path.getsize(path):,} B)')
    print(f"  정가표 {D['pricelist']} 「{D['sheet']}」 · 저장 {saved} KST · 적용일 {eff or '못 읽음'} · 등록 정가 {D['master_src']}")
    print(f"  구간표 {len(D['combos'])}조합 · 등록 품목 {len(D['registered']):,}개 · 사업장 다름 {len(D['conflict'])} · 못 찾은 블록 {len(missing)}"
          + (f" ({' · '.join(missing)})" if missing else ''))
    return path


def effective_date(pl_path):
    """적용일 — 엔진이 읽는 「정가표(YY.MM)」 시트 머리(A1)는 앞 판 날짜(26.10 시트 = 26.09.01)라 쓰지 않고,
    같은 파일의 외부 공개용 「정가_외부」 시트 머리(A1)를 읽는다(2026-12-10 확인: 26.11.01 · 읽을 수 있는 구간표 83조합이
    「정가표(26.10)」와 모두 같음 · 몰 /regrind 「2026-11-01 정가표 기준」 견본 3건 정가 일치). 없으면 ''."""
    try:
        import openpyxl
        wb = openpyxl.load_workbook(pl_path, read_only=True, data_only=True)
        if '정가_외부' in wb.sheetnames:
            v = next(wb['정가_외부'].iter_rows(min_row=1, max_row=1, max_col=1, values_only=True))[0]
            return f'{str(v).strip()} (같은 파일 「정가_외부」 시트 머리)' if v else ''
    except Exception:
        return ''
    return ''


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    main()
