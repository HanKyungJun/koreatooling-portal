/* 재연마 정가 조회 — 해석 · 조회 로직 (2026-10-27 Cowork)
 * scripts/price_lookup.py 와 같은 규칙. 데이터는 window.PRICE_DATA(price-data.js) 를 읽는다.
 * 사용: PriceLookup.answer("10파이 2날 볼 고경도") → {q, rows:[{name,status,price,src}]}
 * 정가만 다룬다(할인율 · 거래처 단가 없음). status 가 OK 가 아니면 값을 보여 주지 않는다.
 */
(function(root){
var DATA=root.PRICE_DATA;
var _conf=null;function conf(){if(!_conf)_conf=new Set(DATA.conflict);return _conf}
const BLOCK_SHAPES=['평','볼','코너','라핑평','라핑볼','라핑코너','리머'];
const SHAPES=[[/라핑\s*(?:볼|ball)/,'라핑볼'],[/라핑\s*(?:코너|cr|레디우스|radius)/,'라핑코너'],[/라핑\s*(?:평|플랫|flat|스퀘어|square)?/,'라핑평'],
 [/테이퍼\s*드릴/,'테이퍼드릴'],[/테이퍼\s*(?:볼|ball)/,'테이퍼볼'],[/테이퍼\s*(?:코너|cr)/,'테이퍼코너'],[/테이퍼\s*(?:평|플랫|flat)?/,'테이퍼평'],[/스[탭텝]\s*드릴/,'스탭드릴'],
 [/리머|reamer/,'리머'],[/드릴|drill/,'드릴'],[/챔퍼|면취|chamfer/,'챔퍼'],[/카운터\s*보[어아]/,'카운터보어'],[/카운터\s*싱크/,'카운터싱크'],
 [/코너\s*r?|레디우스|radius|\bcr\b|코너알/,'코너'],[/볼|ball|\bbe\b/,'볼'],[/평|플랫|flat|스퀘어|square|\bfe\b/,'평']];
const PARTS=[[/밑\s*(?:옆날|외경|골수리)/,'밑옆날'],[/밑날\s*\+\s*외경|밑날외경/,'밑옆날'],[/골\s*수리/,'골수리'],[/밑날|선단|바닥날|엔드날|end/,'밑날'],[/옆날|외경|side/,'옆날']];
const COATS=[[/비\s*코팅|무\s*코팅|노\s*코팅|코팅\s*(?:없|안|x)|non[\s-]*coat/,'비코팅'],[/고경도/,'고경도코팅'],[/일반\s*코팅|일반|코팅/,'일반코팅']];
const MATS=[[/초경|카바이드|carbide|초경합금/,'초경'],[/hss|하이스|고속도강|하이스피드/,'HSS']];
const BW={'한':1,'두':2,'세':3,'네':4,'다섯':5,'여섯':6};
const COAT_LABEL={'비코팅':'비코팅','일반코팅':'일반 코팅','고경도코팅':'고경도 코팅'};
function cut(t,m){return t.slice(0,m.index)+' '+t.slice(m.index+m[0].length)}
function parseQuery(text){
 let t=' '+String(text).toLowerCase().replace(/[ØΦφ]/g,'ø')+' ';t=t.replace(/([가-힣])(\d)/g,'$1 $2');
 const q={},assumed=[];
 if((text.match(/\//g)||[]).length>=5){const p=text.split('/').map(s=>s.trim());const b=p[0].match(/^(\d+)/),d=p[2].match(/^([\d.]+)/);
  if(b&&d){Object.assign(q,{blade:+b[1],shape:p[1]==='라핑'?'라핑평':p[1],dia:+d[1],mat:p[3].toLowerCase()==='hss'?'HSS':p[3],part:p[4],coat:p[5].replace(/\s/g,'')});return finish(q,assumed)}}
 /* 2026-10-30 전장 — 「L120」 「전장 120」 「전장 100 초과」. 직경보다 먼저 떼어 낸다 */
 const LR=lenRule();let lm=t.match(/(?:\bl|전장|oal)\s*(\d{2,3}(?:\.\d+)?)\s*(?:mm)?\s*(초과|이상|이하|미만)?/);
 if(lm){const L=+lm[1],w=lm[2]||'';q.L=L;q.lclass=(w==='이하'||w==='미만')?null:((L>LR.exlong_gt||(w==='초과'&&L>=LR.exlong_gt))?'exlong':((L>LR.long_gt||(w==='초과'&&L>=LR.long_gt))?'long':null));t=cut(t,lm)}
 let m=t.match(/(?<![\d.])(\d{1,2})\s*(?:날|f\b|flute|fl\b|낭)/)||t.match(/(한|두|세|네|다섯|여섯)\s*날/);
 if(m){q.blade=/\d/.test(m[1])?+m[1]:BW[m[1]];t=cut(t,m)}
 const rr=t.match(/\br\s*(\d+(?:\.\d+)?)/);if(rr){q.r=+rr[1];t=cut(t,rr)}
 m=t.match(/(?:ø|파이|phi|\bd)\s*(\d+(?:\.\d+)?)/)||t.match(/(\d+(?:\.\d+)?)\s*(?:mm|파이|ø|phi)/)||t.match(/(\d+(?:\.\d+)?)/);
 if(m){q.dia=+m[1];t=cut(t,m)}
 for(const s of DATA.extra_shapes){if(t.includes(s.toLowerCase())){q.shape=s;break}}
 for(const [pats,key] of [[SHAPES,'shape'],[PARTS,'part'],[COATS,'coat'],[MATS,'mat']]){if(key in q)continue;for(const [re,v] of pats){if(re.test(t)){q[key]=v;break}}}
 if(!q.shape&&q.r!=null)q.shape='코너';
 return finish(q,assumed)}
function finish(q,assumed){if(!q.mat){q.mat='초경';assumed.push('재질 = 초경(입력 없음)')}if(!q.part){q.part='밑날';assumed.push('가공부 = 밑날(입력 없음)')}
 q.missing=['shape','dia'].filter(k=>q[k]==null);q.assumed=assumed;return q}
const g=x=>String(+(+x).toFixed(4));
/* 2026-10-30 전장 할증(decisions 2026-10-30 (10) · (11)) — 외경 · 옆날 · 골수리만, OK 줄만. 배수는 데이터 length_rule(정가표 블록 메모) */
const LEN_LABEL={long:'전장 100 mm 초과',exlong:'전장 150 mm 초과'};
function lenRule(){return (DATA&&DATA.length_rule)||{long_gt:100,exlong_gt:150,parts:['옆날','밑옆날','골수리'],factor:{'초경':[1.2,1.5],'초경라핑':[1.5,2],'HSS':[1.5,2]}}}
function lenFactors(m,s){const LR=lenRule();return LR.factor[m==='HSS'?'HSS':(String(s).indexOf('라핑')===0?'초경라핑':'초경')]}
function applyLength(r,m,s,p,lc){const LR=lenRule();if(r.status!=='OK'||r.price==null||LR.parts.indexOf(p)<0||s==='드릴')return r;const f=lenFactors(m,s);const o=Object.assign({},r);
 if(lc==='long'||lc==='exlong'){const k=lc==='long'?f[0]:f[1];o.base_price=r.price;o.price=Math.round(r.price*k);o.length=LEN_LABEL[lc];o.src=r.src+` · ${LEN_LABEL[lc]} 할증 ×${k} — 입고 때 실제 전장 확인`}
 else o.src=r.src+` · 전장 100 mm 초과 ×${f[0]} · 150 mm 초과 ×${f[1]} 할증 — 입고 때 확인 후 다시 안내`;return o}
function stdName(b,s,d,m,p,c){return `${b}날/${s}/${g(d)}mm/${m}/${p}/${COAT_LABEL[c]||c}`}
function key(nm){const p=String(nm).split('/').map(s=>s.trim());if(p.length<6)return String(nm).replace(/\s+/g,'').toLowerCase();
 const dm=p[2].match(/^([\d.]+)/);const dia=dm?g(dm[1]):p[2].toLowerCase();const shape=p[1]==='라핑'?'라핑평':p[1];let part=p[4].replace(/ /g,'');
 if(['밑골수리','밑옆날','밑골수리날'].includes(part))part='밑옆날';
 return [p[0].replace(/\s+/g,''),shape,dia,p[3].toLowerCase(),part,p[5].replace(/ /g,'')].join('/').toLowerCase()}
var _open=null;function openSet(){if(!_open)_open=new Set(DATA.open||[]);return _open}
function band(runs,d,k){const st=DATA.step;for(const [a,b,v] of runs){if(d>a-st+1e-9&&d<=b+1e-9)return v}
 const l=runs[runs.length-1];if(!l||!(d>l[1]))return null;
 /* 2026-12-10(decisions 2026-12-10 (3)): 데이터 open 목록(정가표 마지막 칸 「N이상」 조합 — price_lookup.py 판정)에 있는 조합만 상한 없음.
    「N이하」로 끝나는 조합은 마지막 칸 상한에서 끝. open 필드가 없는 옛 데이터는 아래 옛 규칙 */
 if(Array.isArray(DATA.open))return openSet().has(k)?l[2]:null;
 /* ~~2026-10-30: 마지막 구간이 내보낸 범위 끝(dmax)까지 이어지면 「N이상」~~ — 「60이하」도 열림으로 읽던 규칙(옛 데이터 하위 호환용으로만 남김) */
 if(DATA.dmax&&l[1]>=DATA.dmax-1e-9)return l[2];return null}
function calcPrice(b,s,d,m,p,c){
 let pk=p;if(['밑골수리','밑옆날','밑골수리날'].includes(pk))pk='밑옆날';
 if(s==='드릴'){if(pk!=='밑날'||b!==2)return null;   /* 2026-10-29: 26.10 정가표부터 드릴 고경도 열 있음 — 값 없으면 combos 에 없어 null */
 const dk=[m,'드릴','밑날',c,'2'].join('|');const r=DATA.combos[dk];return r?band(r,d,dk):null}
 if(!BLOCK_SHAPES.includes(s))return null;const k=[m,s,pk,c,b===2?'2':'4'].join('|');const r=DATA.combos[k];return r?band(r,d,k):null}

/* 2026-12-11 속도: 등록 품목을 「날수/형상/재질/가공부/코팅」별 직경 목록으로 한 번만 묶어 둔다(결과 같음 — 카톡 봇 CPU 10 ms 한도, 옛 판 .bak_20261211near) */
var _reg=null;function regIdx(){if(!_reg){_reg=new Map();for(const kk in DATA.registered){const q=kk.split('/');if(q.length<6)continue;const gk=q[0]+'\u0001'+q[1]+'\u0001'+q.slice(3).join('/');let a=_reg.get(gk);if(!a)_reg.set(gk,a=[]);a.push(+q[2])}}return _reg}
function nearest(k){const p=k.split('/');if(p.length<6)return '';const d=+p[2];const c=[];
 for(const v of (regIdx().get(p[0]+'\u0001'+p[1]+'\u0001'+p.slice(3).join('/'))||[]))c.push([Math.abs(v-d),v]);
 return c.sort((a,b)=>a[0]-b[0]).slice(0,2).map(x=>'Ø'+g(x[1])).join(' · ')}
function priceOne(b,s,d,m,p,c){const name=stdName(b,s,d,m,p,c),k=key(name);const calc=calcPrice(b,s,d,m,p,c);const reg=DATA.registered[k];
 if(s==='리머'&&String(c).indexOf('고경도')>=0)return{name,status:'확인 필요',price:null,src:'리머 고경도 코팅은 정가표에 가격 칸 없음 — 담당자 확인'};// 2026-10-30
 if(conf().has(k))return{name,status:'확인 필요',price:null,src:'사업장 파일끼리 등록 정가가 다름'};
 if(calc!=null&&reg!=null&&Math.abs(calc-reg)>0.5)return{name,status:'확인 필요',price:null,src:'정가표 계산값과 등록 정가가 다름'};
 if(calc!=null)return{name,status:'OK',price:calc,src:`${DATA.sheet}`+(reg!=null?' · 등록 품목':' · 미등록 규격')};
 if(reg!=null&&s==='드릴')return{name,status:'확인 필요',price:null,src:'정가표 드릴 구간 밖(가격표 없음) — 담당자 확인'};// 2026-10-30: 26.10 드릴 표 밖은 ERP 옛 정가
 if(reg!=null)return{name,status:'OK',price:reg,src:'등록 품목 정가'};
 const n=nearest(k);return{name,status:'없음',price:null,src:'정가표·등록 품목에 없음 — 담당자 확인'+(n?` (가까운 등록 규격: ${n})`:'')}}
function answer(text){const q=parseQuery(text);const res={query:text,q,rows:[]};if(q.missing.length)return res;
 const bl=q.blade?[q.blade]:[2,4],co=q.coat?[q.coat]:['비코팅','일반코팅','고경도코팅'];
 if(!q.blade)q.assumed.push('날수 입력 없음 → 2날 · 4날(3날 이상 같은 값) 모두 표시');if(!q.coat)q.assumed.push('코팅 입력 없음 → 세 가지 모두 표시');
 for(const b of bl)for(const c of co)res.rows.push(applyLength(priceOne(b,q.shape,q.dia,q.mat,q.part,c),q.mat,q.shape,q.part,q.lclass));return res}

root.PriceLookup={answer:answer,parseQuery:parseQuery,priceOne:priceOne,applyLength:applyLength,lenFactors:lenFactors,key:key,COAT_LABEL:COAT_LABEL,g:g,data:function(){return DATA}};
})(typeof window!=='undefined'?window:globalThis);
