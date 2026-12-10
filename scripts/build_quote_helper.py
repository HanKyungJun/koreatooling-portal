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
2026-12-10 고르기(코드 카드 quote-helper-choose-2026-12-10 · 한경준님 시범 의견 11:52): 「코팅 확인」 줄은 후보끼리 다른 항목마다
  버튼 묶음(판정 칸 아래 줄) → 다 고르면 「OK(고름)」 · 금액 · 합계 · 답장 다시 계산. 이유 글은 실제로 빠진 항목(날수 · 코팅 …).
  「확인 필요」 · 「정보 부족」 · 「대상 아님」은 버튼 없음. 메모 첫 줄 = 가정한 것. 문의를 고치거나 「판정하기」 → 고른 것 초기화.
2026-12-10 오후 B안 「줄마다 카드」(코드 카드 quote-helper-layout-b · 한경준님 13:14 선택): 「2. 줄별 판정」 표 → 카드.
  첫 줄 = 번호. 문의 줄 × 수량 · 판정 칩 · 오른쪽 금액(OK 소계 / 「고르면 금액」 / 「답장에 확인 후 안내」) · 둘째 줄 = 품목명 · 개당 정가 또는 이유.
  「코팅 확인」 카드만 테두리 강조 + 카드 안 버튼(다 고르면 강조 풀림) · 카드 아래 작은 글씨 한 줄(가정 · 사내 참고 후보) · 위에 요약 한 줄.
  판정 · 고르기 규칙(quote_helper_core.js) · 답장 문구는 그대로.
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
/* 2026-12-10 B안 「줄마다 카드」 */
.sum{background:#fff;border:1px solid var(--ink);border-radius:8px;padding:8px 12px;margin-bottom:8px;display:flex;gap:4px 14px;flex-wrap:wrap;align-items:baseline}
.sum b{font-family:Arial,sans-serif;font-size:15px}.sum .tt{margin-left:auto;font-weight:bold;white-space:nowrap}.sum .tt .num{font-size:16px}
.cd{background:#fff;border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin-bottom:8px}
.cd.need{border:2px solid var(--org);background:#fffaf6}
.cd .c1{display:flex;gap:6px 10px;align-items:baseline;flex-wrap:wrap}
.cd .c1 .ql{font-weight:bold;word-break:break-all}.cd .c1 .ql .num{font-weight:normal}
.cd .c1 .amt{margin-left:auto;text-align:right;white-space:nowrap}.cd .c1 .amt b{font-size:16px}.cd .c1 .amt small{font-size:12px;color:var(--sub)}
.cd .c2{margin-top:4px;font-size:13px}
.cd .pkb{margin-top:8px;padding-top:8px;border-top:1px dashed var(--line)}
.cd .c3{margin-top:6px;font-size:12px;color:var(--sub);line-height:1.6}
.chip{display:inline-block;padding:2px 8px;border-radius:10px;font-size:12px;white-space:nowrap;border:1px solid var(--ink)}
.s-OK{background:var(--ink);color:#fff}.s-코팅확인{background:var(--lav)}.s-확인필요{background:var(--cream)}
.s-정보부족{background:#fff;border-style:dashed}.s-대상아님{background:#fff;color:var(--sub);border-color:var(--sub)}
.part{color:var(--org)}
#copied{font-size:12px;color:var(--org);margin-left:6px}
.grp{margin:2px 0 8px}.grp .q{font-size:13px;font-weight:bold;margin-bottom:5px}.grp .bs{display:flex;flex-wrap:wrap;gap:8px}
button.pk{font-size:15px;padding:10px 16px;min-height:44px;border-radius:8px;border:2px solid var(--ink);background:#fff;line-height:1.3;text-align:left}
button.pk small{display:block;font-size:12px;color:var(--sub)}button.pk.on{background:var(--ink);color:#fff}button.pk.on small{color:#e9e6ef}
button.pk.no{border-style:dashed}button.undo{font-size:12px;padding:5px 10px}
.full{font-size:11px;color:var(--sub);line-height:1.6;margin-top:4px}.full b{color:var(--ink);font-weight:normal;text-decoration:underline}
.stale{font-size:12px;color:var(--org);margin-left:6px}
footer{font-size:12px;color:var(--sub);margin-top:18px;line-height:1.7}
@media (max-width:720px){main{padding:12px 10px 32px}header{padding:12px 14px}header h1{font-size:18px}
 .cd{padding:10px}.sum .tt{margin-left:0}button.pk{flex:1 1 140px}}
</style></head><body>
<header><h1><b>▶</b>견적 응답 도우미 <span style="font-weight:normal;font-size:14px">— 시범판 · 사내 전용</span></h1>
<div class="meta" id="meta"></div></header>
<main>
<div class="warn"><b>공표 정가만 씁니다</b>(할인 적용 전 · 부가세 별도 · 개당 — 마이다스몰 재연마 신청 화면과 같은 판). 할인율 · 거래처 단가는 없습니다. 판정이 <b>OK</b> 인 줄만 금액이 나가고, 나머지는 답장에 「확인 후 따로 안내」로 들어갑니다. 「코팅 확인」 줄은 고객에게 확인한 날수 · 코팅을 버튼으로 고르면 그 줄도 금액이 나갑니다. 고르기 전 후보 금액은 사내 참고용이며 답장에는 넣지 않습니다.</div>
<h2>1. 고객 문의 붙여넣기</h2>
<textarea id="q" placeholder="줄마다 「규격 / 수량」 — 예)&#10;Ø10 2날 볼 고경도 / 5&#10;6 4날 평 / 3&#10;초경 드릴 22mm 2날 비코팅 / 1"></textarea>
<div class="btns"><button class="main" id="go">판정하기</button><button id="ex">예시 넣기</button><button id="clr">지우기</button>
<span class="hint">규격과 수량 사이는 「 / 」(띄어쓰기 + / + 띄어쓰기) 또는 탭(엑셀에서 두 칸 복사). 「2날/볼/10mm/…」처럼 붙은 / 는 규격으로 읽습니다. 수량 뒤 「개」는 빼고 읽습니다.</span></div>
<h2>2. 줄별 판정</h2>
<div class="hint" style="margin-bottom:6px">「코팅 확인」 카드(주황 테두리)는 카드 안 버튼으로 날수 · 코팅을 고르면 그 줄 금액이 정해집니다(고객에게 확인한 값을 고르세요).<span class="stale" id="stale"></span></div>
<div id="sum" class="sum" style="display:none"></div>
<div id="cards"><p class="hint">문의를 붙여 넣고 「판정하기」를 누르세요.</p></div>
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
const WHY = {'정보 부족': '형상 · 직경 확인 필요', '대상 아님': '정가표 대상이 아닌 공구', '확인 필요': ''};
/* 2026-12-10 ~~'코팅 확인': '코팅 종류 확인 필요'(고정)~~ → 실제로 빠진 항목(QuoteHelper.missingText — 날수 · 코팅 …) */
const why = x => x.status === '코팅 확인' ? QuoteHelper.missingText(x) : (WHY[x.status] || '');
let last = null, picks = [];
function run(){
  last = QuoteHelper.quotePaste($('q').value);
  picks = last.lines.map(() => ({}));   // 판정하기 → 고른 것 초기화
  $('stale').textContent = '';
  render();
}
function eff(){ return last.lines.map((x, i) => QuoteHelper.choose(x, picks[i])); }
function btnLabel(x, i, g, v){
  const p = Object.assign({}, picks[i], {[g.idx]: v});
  const m = QuoteHelper.matchOptions(x, p), ok = m.filter(o => o.status === 'OK').map(o => o.price);
  if (m.length === 1) return m[0].status === 'OK' ? won(m[0].price) : '정가표 밖';
  if (!ok.length) return '정가표 밖';
  const lo = Math.min(...ok), hi = Math.max(...ok);
  return lo === hi ? won(lo) : `${won(lo)} ~ ${won(hi)}`;
}
function pickBox(x, i){
  const G = QuoteHelper.pickGroups(x);
  if (!G.length) return '';
  const P = picks[i], m = QuoteHelper.matchOptions(x, P), done = G.every(g => P[g.idx] != null);
  const grp = G.map(g => `<div class="grp"><div class="q">${esc(g.label)}${g.label === '코팅' ? ' 종류' : ''}를 골라 주세요</div><div class="bs">`
    + g.values.map(v => { const lab = btnLabel(x, i, g, v);
        return `<button class="pk${P[g.idx] === v ? ' on' : ''}${lab === '정가표 밖' ? ' no' : ''}" data-i="${i}" data-k="${g.idx}" data-v="${esc(v)}">${esc(v)}<small class="num">${esc(lab)}</small></button>`; }).join('')
    + `</div></div>`).join('');
  const full = '<div class="full">후보 품목명: ' + x.options.map(o => { const hit = Object.keys(P).length && m.indexOf(o) >= 0;
      return (hit ? '<b>' : '') + esc(o.name) + ' — ' + (o.status === 'OK' ? won(o.price) : esc(o.status)) + (hit ? '</b>' : ''); }).join(' · ') + '</div>';
  const undo = Object.keys(P).length ? `<button class="undo" data-undo="${i}">고르기 취소</button>` : '';
  return `<div class="pkb">${grp}${undo}${full}</div>`;
}
/* 2026-12-10 B안: 카드 아래 작은 글씨 한 줄 — 가정한 것 · 고른 것 · 메모 · 사내 참고 후보(「확인 필요」 줄) */
function memo(x){
  const A = x.assumed || [];
  const rest = String(x.note || '').split(' · ').filter(t => t && A.indexOf(t) < 0 && !/^(날수|코팅) 입력 없음$/.test(t));   // 빠진 항목은 둘째 줄 이유 글로
  if (x.chosen) rest.unshift('고른 것: ' + Object.keys(x.picks).map(k => x.picks[k]).join(' · '));
  if (x.status === 'OK' && x.src) rest.push(x.src);
  const out = [];
  if (A.length) out.push('가정: ' + A.join(' · '));
  if (rest.length) out.push(rest.join(' · '));
  if (x.status === '확인 필요' && x.options.length) out.push('사내 참고 후보: ' + x.options.map(o => `${o.name} — ${o.status}`).join(' · '));
  return esc(out.join(' / '));
}
function card(x, i){
  const need = x.status === '코팅 확인', chip = x.chosen ? `${x.status}(고름)` : x.status, w = why(x);
  const amt = x.status === 'OK' ? (x.subtotal != null ? `<b class="num">${won(x.subtotal)}</b>` : '<small>수량 확인 후 금액</small>')
    : need ? '<small>고르면 금액</small>' : '<small>답장에 확인 후 안내</small>';
  const c2 = x.status === 'OK' ? `${esc(x.name)} · 개당 <span class="num">${won(x.price)}</span>` : esc(need ? w : (x.chosen ? x.name : (w || x.name)));
  const m = memo(x);
  return `<div class="cd${need ? ' need' : ''}" data-st="${esc(x.status)}"><div class="c1"><span class="ql">${i + 1}. ${esc(String(x.spec || '').trim())}${x.qty != null ? ` <span class="num">× ${nq(x.qty)}</span>` : ''}</span>`
    + `<span class="chip s-${x.status.replace(/ /g, '')}">${esc(chip)}</span><span class="amt">${amt}</span></div>`
    + (c2 ? `<div class="c2">${c2}</div>` : '') + pickBox(last.lines[i], i) + (m ? `<div class="c3">${m}</div>` : '') + `</div>`;
}
function render(){
  const L = eff(), R = QuoteHelper.summarize(L);
  $('cards').innerHTML = L.map(card).join('') || '<p class="hint">읽은 줄이 없습니다.</p>';
  const nOK = L.filter(x => x.status === 'OK').length, nPick = L.filter(x => x.status === '코팅 확인').length;
  const nSum = L.filter(x => x.status === 'OK' && x.subtotal != null).length;
  $('sum').style.display = L.length ? '' : 'none';
  $('sum').innerHTML = L.length ? `<span>OK <b>${nOK}</b></span><span>· 고를 것 <b>${nPick}</b></span><span>· 확인 후 안내 <b>${L.length - nOK - nPick}</b></span>`
    + `<span class="tt">${R.complete ? '합계' : `<span class="part">일부 합계</span><span class="hint" style="font-weight:normal">(OK ${nSum}줄만 · 전체 ${L.length}줄)</span>`} <span class="num">${won(R.total) || '—'}</span></span>` : '';
  $('reply').value = reply(R);
  $('copied').textContent = '';
}
$('cards').addEventListener('click', e => {
  const b = e.target.closest('button');
  if (!b || !last) return;
  if (b.dataset.undo != null) { picks[+b.dataset.undo] = {}; render(); return; }
  if (b.dataset.i == null) return;
  const P = picks[+b.dataset.i], k = b.dataset.k;
  if (P[k] === b.dataset.v) delete P[k]; else P[k] = b.dataset.v;   // 같은 버튼 다시 누르면 그 항목만 풀림
  render();
});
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
      const w = why(x);
      out.push(`   확인 후 따로 안내드리겠습니다.${w ? ` (${w})` : ''}`);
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
$('q').addEventListener('input', () => {   // 문의를 고치면 고른 것 초기화
  if (last && picks.some(p => Object.keys(p).length)) { picks = last.lines.map(() => ({})); render(); }
  if (last) $('stale').textContent = '문의가 바뀌었습니다 — 「판정하기」를 다시 누르세요';
});
$('foot').innerHTML = `· 판정 규칙: ${esc(M.rule)} — 엔진은 정가 조회 · 쇼핑몰 위젯과 같은 것(price_lookup_core.js) + 여러 줄 판정(quote_price.py 를 옮긴 quote_helper_core.js).`
  + `<br>· 판정: OK = 금액 하나로 정해짐 · 코팅 확인 = 코팅(또는 날수)을 안 적어 후보 여럿 — 버튼으로 고르면 「OK(고름)」 · 확인 필요 = 정가표 계산값 ≠ 등록 정가 · 사업장끼리 다름 · 드릴 표 밖 등 · 정보 부족 = 형상 · 직경을 못 읽음 · 대상 아님 = SKD 등 정가표 없음.`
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
