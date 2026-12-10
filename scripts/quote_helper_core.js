/* 견적 응답 도우미 — 여러 줄 견적 판정 (2026-12-10 Code, 코드 카드 quote-helper-2026-12-10 · decisions 2026-12-10 (1))
 * scripts/quote_price.py 의 price_line · quote_row 를 그대로 옮긴 것 — 규칙: wiki/standards/재연마-견적-판정-명세.md §4
 * 엔진은 price_lookup_core.js(window.PriceLookup) — 이 파일보다 먼저 읽어야 한다.
 * 정가만 다룬다(할인율 · 거래처 단가 없음). OK 가 아닌 줄은 금액을 내보내지 않는다.
 *
 * 줄 상태: OK · 코팅 확인 · 확인 필요 · 정보 부족 · 대상 아님 (quote_price.py 머리말과 같음)
 * 붙여넣기 나눔(화면 전용 · parsePaste): 줄마다 「규격 / 수량」 — quote_price 와 같은 「 / 」(띄어쓰기 + / + 띄어쓰기) 또는 탭.
 *   「2날/볼/10mm/…」처럼 띄어쓰기 없는 / 는 규격의 일부로 둔다. 수량 뒤 「개 · ea · pcs · 자루 · 본」은 떼고 읽는다.
 *   규격에 SKD 가 있으면 재질 SKD → 대상 아님(quote_price 의 재질 칸 「SKD」와 같은 판정).
 */
(function(root){
var PL = root.PriceLookup;

function split(s){ return String(s == null ? '' : s).split(' / ').map(function(x){ return x.trim(); }); }

/* quote_price._qty — float(쉼표 뺀 값), 못 읽으면 null. 정수면 정수 */
function qty(s){
  var t = String(s == null ? '' : s).replace(/,/g, '').trim();
  if (!/^[+-]?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$/i.test(t)) return null;
  var q = parseFloat(t);
  return isFinite(q) ? q : null;
}

/* quote_price.price_line — 규격 한 줄 → {spec, qty, status, name, price, subtotal, options, note} */
function priceLine(spec, q, material){
  material = material || '';
  var mat = (material === '초경' || material === 'HSS') ? material : '';
  var out = {spec: spec, qty: q, status: '', name: '', price: null, subtotal: null, options: [], note: ''};
  if (material === 'SKD' || material === '기타') {
    out.status = '대상 아님'; out.note = '재질 ' + material + ' — 정가표 없음, 담당자 확인'; return out;
  }
  var res = PL.answer((mat + ' ' + spec).trim());
  if (res.q.missing.length) {
    var W = {shape: '형상(평/볼/코너…)', dia: '직경'};
    var miss = []; res.q.missing.forEach(function(m){ if (miss.indexOf(W[m]) < 0) miss.push(W[m]); });
    out.status = '정보 부족'; out.note = miss.join(' · ') + ' 미기재 — 담당자 확인'; return out;
  }
  var rows = res.rows;
  var assumed = res.q.assumed.filter(function(a){ return a.indexOf('모두 표시') < 0; });
  if (assumed.length) out.note = assumed.join(' · ');
  if (rows.length === 1) {
    var r = rows[0];
    out.name = r.name; out.price = r.status === 'OK' ? r.price : null;   // OK 아닌 줄은 금액 없음(명세 §3)
    out.src = r.src;
    if (r.status === 'OK') {
      out.status = 'OK';
      if (q != null && r.price != null) out.subtotal = r.price * q;
    } else {
      out.status = r.status === '확인 필요' ? '확인 필요' : '정보 부족';
      out.note = [out.note, r.src].filter(Boolean).join(' · ');
    }
    return out;
  }
  out.options = rows.map(function(r){ return {name: r.name, price: r.status === 'OK' ? r.price : null, status: r.status}; });
  if (!rows.some(function(r){ return r.status === 'OK'; })) {
    out.status = '확인 필요';
    out.note = [out.note, '코팅 · 날수와 관계없이 정가표 밖 — 담당자 확인'].filter(Boolean).join(' · ');
    return out;
  }
  out.status = '코팅 확인';
  var why = res.q.assumed.filter(function(a){ return a.indexOf('모두 표시') >= 0; }).map(function(w){ return w.split('→')[0].trim(); });
  out.note = [out.note].concat(why).filter(Boolean).join(' · ');
  return out;
}

/* quote_price.quote_row — {cat, mat, spec, qty}(spec · qty 는 「 / 」로 여러 줄) → {applicable, reason, lines, total, complete} */
function quoteRow(o){
  var cat = String(o.cat || '').trim(), mat = String(o.mat || '').trim();
  var specs = split(o.spec), qtys = split(o.qty);
  if (cat && cat !== '재연마') return {applicable: false, reason: '구분 「' + cat + '」 — 재연마만 자동 계산', lines: [], total: null, complete: false};
  var lines = [];
  specs.forEach(function(sp, i){
    if (!sp) return;
    var q = i < qtys.length ? qty(qtys[i]) : null;
    lines.push(priceLine(sp, q, mat));
  });
  if (qtys.length !== specs.length) lines.forEach(function(ln){ ln.note = [ln.note, '규격 · 수량 줄 수가 다름 — 짝 확인'].filter(Boolean).join(' · '); });
  return summarize(lines);
}

function summarize(lines){
  var ok = lines.filter(function(ln){ return ln.status === 'OK' && ln.subtotal != null; });
  var total = ok.length ? ok.reduce(function(s, ln){ return s + ln.subtotal; }, 0) : null;
  return {applicable: true, reason: '', lines: lines, total: total, complete: lines.length > 0 && ok.length === lines.length};
}

/* 화면 붙여넣기 → 줄 목록 [{raw, spec, qtyText, mat}] */
var UNIT = /\s*(개|ea|pcs|pc|자루|본)\s*$/i;
function parsePaste(text){
  var out = [];
  String(text || '').split(/\r?\n/).forEach(function(raw){
    var s = raw.replace(/^\s*(?:\d+[.)]|[-*·•])\s+/, '').trim();   // 앞 번호 · 글머리표
    if (!s) return;
    var parts = s.indexOf('\t') >= 0 ? s.split('\t').map(function(x){ return x.trim(); }).filter(Boolean) : split(s);
    var spec = s, qt = '';
    if (parts.length >= 2) { qt = parts[parts.length - 1].replace(UNIT, ''); spec = parts.slice(0, -1).join(' / '); }
    out.push({raw: raw, spec: spec, qtyText: qt, mat: /skd/i.test(spec) ? 'SKD' : ''});
  });
  return out;
}

/* 붙여넣기 전체 → 판정. 줄마다 수량이 따로라 quote_row 의 「줄 수 다름」 대신 수량 없는 줄에 표시 */
function quotePaste(text){
  var lines = parsePaste(text).map(function(p){
    var q = qty(p.qtyText);
    var ln = priceLine(p.spec, q, p.mat);
    if (q == null) ln.note = [ln.note, p.qtyText ? '수량 「' + p.qtyText + '」 못 읽음' : '수량 없음'].filter(Boolean).join(' · ');
    ln.raw = p.raw;
    return ln;
  });
  return summarize(lines);
}

root.QuoteHelper = {priceLine: priceLine, quoteRow: quoteRow, parsePaste: parsePaste, quotePaste: quotePaste, qty: qty, split: split};
})(typeof window !== 'undefined' ? window : globalThis);
