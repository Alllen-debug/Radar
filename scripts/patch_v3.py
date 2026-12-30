#!/usr/bin/env python3
"""Round 3: the new Stocks tab (search, recommended, tracked group, central stocks and ETFs,
inner tabs), a page for every security with charts from one day to 10 years, about the
company, its character and links to financial reports. Edits site/index.html in place."""
import sys

p = sys.argv[1]
h = open(p, encoding="utf-8").read()


def rep(old, new, count=1):
    global h
    n = h.count(old)
    assert n == count, (n, old[:90])
    h = h.replace(old, new)


# ---------- data file ----------
rep('<script src="live.js"></script>', '<script src="live.js"></script>\n<script src="x.js"></script>')

# ---------- styles ----------
rep('.fl{display:grid;',
    '.ssearch{position:relative;margin:6px 0 12px}.ssearch input{width:100%;font-size:17px;padding:12px 16px;border-radius:14px;border:1px solid var(--line);background:var(--panel);color:var(--ink)}'
    '.sres2{position:absolute;inset-inline:0;top:calc(100% + 4px);z-index:20;background:var(--panel2);border:1px solid var(--line);border-radius:14px;max-height:60vh;overflow:auto;box-shadow:0 10px 30px rgba(0,0,0,.35)}'
    '.sres2 a{display:flex;justify-content:space-between;gap:10px;padding:10px 14px;color:var(--ink);text-decoration:none;border-bottom:1px solid var(--line)}.sres2 a:hover,.sres2 a.on{background:var(--panel)}'
    '.sres2 small{color:var(--mut)}.sres2 .tag{margin:0}.grp{margin:22px 0 8px;display:flex;align-items:baseline;gap:10px}.grp h3{margin:0}.grp small{color:var(--mut)}'
    '.rec{display:inline-block;font-size:12px;padding:1px 9px;border-radius:99px;background:rgba(255,143,163,.15);color:var(--rose);margin:0 0 4px}'
    '.trk{display:inline-block;font-size:12px;padding:1px 9px;border-radius:99px;background:rgba(140,196,255,.15);color:var(--sky);margin:0 0 4px}'
    '.xr .wn small .tag{margin:0}.rng{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}.rng button{border:1px solid var(--line);background:var(--panel);color:var(--mut);border-radius:99px;padding:4px 12px;cursor:pointer}'
    '.rng button[aria-pressed=true]{background:var(--panel2);color:var(--ink);border-color:var(--sky)}.xsent{margin:6px 0 0;font-size:15px}'
    '.chr{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin:10px 0}.chr div{background:var(--panel2);border-radius:12px;padding:9px 12px}.chr small{display:block;color:var(--mut);font-size:12px}'
    '.links a{display:block;margin:6px 0}\n'
    '.fl{display:grid;')

# ---------- market data (x.json) + helpers, after the live module ----------
rep("const lvApply=d=>{",
    r"""/* ---------- market data for the Stocks tab (x.json) and the search list (universe.json) ---------- */
const XD={gen:null,items:[],by:{},sym:{},cors:null};
const xApply=d=>{if(!d||!Array.isArray(d.items))return false;if(d.generated===XD.gen)return false;XD.gen=d.generated;XD.items=d.items;XD.cors=d.cors_yahoo;XD.by={};XD.sym={};
 for(const x of d.items){XD.by[x.id]=x;XD.sym[x.sym]=x}return true};
xApply(window.RADAR_X);
let UNI=null,UNIp=null;
const uniLoad=()=>UNIp||(UNIp=fetch('universe.json',{cache:'no-store'}).then(r=>r.ok?r.json():null).then(d=>{UNI=d&&Array.isArray(d.rows)?d.rows:[];return UNI}).catch(()=>{UNI=[];return UNI}));
const HC={};
const hLoad=sym=>HC[sym]||(HC[sym]=fetch('h/'+encodeURIComponent(sym.replace(/[^A-Za-z0-9.-]/g,'_'))+'.json',{cache:'no-store'}).then(r=>r.ok?r.json():null).catch(()=>null));
const xid=sym=>'x-'+sym;
const lvApply=d=>{""")

rep("V.home=()=>{const d=new Date(),hr=",
    r"""/* any security: radar pick (stockOf), one with full data (XD) or one only from the search list */
const uniRow=sym=>(UNI||[]).find(r=>r[0]===sym);
const isRadar=id=>!!stockOf(id);
const xOf=id=>XD.by[id]||(id.startsWith('x-')?XD.sym[id.slice(2)]:null);
const pageHref=id=>isRadar(id)?'#s-'+id:'#x-'+encodeURIComponent(id.startsWith('x-')?id.slice(2):id);
const xName=x=>x.en||x.sym;
const xMkt=x=>x.ex==='TASE'?'ת"א':'ארה"ב';
const xCur=x=>cur(x.cur||(x.ex==='TASE'?'ILS':'USD'));
const followIds=()=>[...new Set([...(R.watchlist||[]),...P.stars])].filter(id=>isRadar(id)||id.startsWith('x-'));
const xSpark=x=>{const vs=(x&&x.spark||[]).filter(v=>v!=null);if(vs.length<3)return '<span></span>';const W=120,H=34,lo=Math.min(...vs),hi=Math.max(...vs);
 const pts=vs.map((v,i)=>`${(i/(vs.length-1)*W).toFixed(1)},${(H-3-(v-lo)/((hi-lo)||1)*(H-6)).toFixed(1)}`).join(' ');
 return `<svg class="spk" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true"><polyline points="${pts}" fill="none" stroke="${vs[vs.length-1]>=vs[0]?'#7fe0b0':'#ff8fa3'}" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>`};
const secRow=id=>{const s=stockOf(id),x=xOf(id),u=!x&&!s&&id.startsWith('x-')?uniRow(id.slice(2)):null;
 const name=s?nmh(s):x?`<bdi dir="ltr">${esc(xName(x))}</bdi>`:`<bdi dir="ltr">${esc(u?.[1]||id.slice(2))}</bdi>`;
 const tk=s?s.ticker:x?x.sym.replace(/\.TA$/,''):id.slice(2).replace(/\.TA$/,'');
 const sub=s?(s.sector_he||mkt(s)):x?(x.type==='etf'?'קרן סל':x.sec||'')+(x.he&&x.he!==x.en?' · '+x.he:''):(u?.[3]==='etf'?'קרן סל':'מניה');
 const p=s?s.price?.value:x?.p,c=s?cur(s.currency):x?xCur(x):'',dc=s?dayChg(s):x?.r?.d1,on=P.stars.includes(id),lock=(R.watchlist||[]).includes(id);
 return `<div class="wr go xr" data-go="${pageHref(id)}" tabindex="0" role="link">
 <span class="wn"><b>${name}</b><small><span dir="ltr">${esc(tk)}</span> · ${esc(sub)} ${s?'<span class="rec">מומלצת למעקב</span>':''}</small></span>
 ${s?spark(s.id):xSpark(x)}
 <span class="wp"><b dir="ltr">${p!=null?c+nf(p):'—'}</b><small>${dc!=null?pct(dc)+' <span class="note">היום</span>':''}</small></span>
 ${lock?'<span class="star" title="ברשימת המעקב שביקשת">★</span>':`<button class="star" data-star="${esc(id)}" aria-pressed="${on}" aria-label="${on?'הסרה מהמעקב':'הוספה למעקב'}">${on?'★':'☆'}</button>`}</div>`};
V.home=()=>{const d=new Date(),hr=""")

# home: tracked list includes everything followed
rep("""const mine=myIds().map(stockOf);const mk=mustKnow();""", """const mine=followIds();const mk=mustKnow();""")
rep("""${mine.length?`<section class="blk"><div class="bh"><h3>המניות שלי</h3><a href="#mine">הכול</a></div><div class="wl">${mine.map(watchRow).join('')}</div>${pfMini()}</section>`:''}""",
    """${mine.length?`<section class="blk"><div class="bh"><h3>במעקב</h3><a href="#mine">הכול</a></div><div class="wl">${mine.map(secRow).join('')}</div>${pfMini()}</section>`:''}""")

# card: recommended label
rep(""" <h3>${nmh(s)}</h3>
 <div class="tk">""", """ <span class="rec">מומלצת למעקב</span>${P.stars.includes(s.id)?' <span class="trk">במעקב</span>':''}<h3>${nmh(s)}</h3>
 <div class="tk">""")

# mine: all tracked securities
rep("""V.mine=()=>{const mine=myIds().map(stockOf);""", """V.mine=()=>{const mine=myIds().map(stockOf),extra=followIds().filter(id=>!isRadar(id));""")
rep("""<p class="lead">המניות שסימנת בכוכב, וגם מה שביקשת ממני בצ'אט.</p>
 ${mine.length?""", """<p class="lead">המניות והקרנות שסימנת בכוכב, וגם מה שביקשת ממני בצ'אט.</p>
 ${extra.length?`<h3>מניות וקרנות נוספות</h3><div class="wl">${extra.map(secRow).join('')}</div><h3 style="margin-top:22px">מומלצות שבמעקב</h3>`:''}
 ${mine.length?""")
rep("""'<div class="empty">עוד לא בחרת מניות. לחץ על ☆ בכרטיס של מניה, או כתוב לי בצ\\'אט שם של מניה או קרן שתרצה לעקוב אחריה.</div>'}`};""",
    """(extra.length?'<p class="note">אין מומלצות במעקב.</p>':'<div class="empty">עוד לא בחרת מניות. בלשונית "מניות" אפשר לחפש כל מניה או קרן וללחוץ ☆.</div>')}`};""")

# ---------- the Stocks tab ----------
a = h.index("V.candidates=()=>{")
b = h.index("const ctable=", a)
h = h[:a] + r"""V.candidates=()=>{const ty=UI.sty||'all',mk=UI.smk||'';const fol=followIds();
 const okX=x=>x&&x.type!=='index'&&(ty==='all'||x.type===ty)&&(!mk||(mk==='il')===(x.ex==='TASE'));
 const okS=s=>(ty==='all'||ty==='stock')&&(!mk||(mk==='il')===(s.exchange==='TASE'));
 const tracked=fol.filter(id=>{const s=stockOf(id);if(s)return okS(s);const x=xOf(id);if(x)return okX(x);const u=uniRow(id.slice(2));return !u||(ty==='all'||u[3]===ty)});
 const recs=R.stocks.filter(s=>okS(s)&&!fol.includes(s.id)).sort(csorts[UI.csort]);
 const central=XD.items.filter(x=>!x.radar&&okX(x)&&!fol.includes(x.id)).sort((a,b)=>(b.prof?.mcap||0)/(b.ex==='TASE'?3.6:1)-(a.prof?.mcap||0)/(a.ex==='TASE'?3.6:1));
 const chip=(k,v,l)=>`<button class="chip" data-sch="${k}" data-v="${v}" aria-pressed="${(UI[k]||(k==='sty'?'all':''))===v}">${l}</button>`;
 return `<h2>מניות וקרנות</h2>
 <div class="ssearch"><input id="sq" type="search" placeholder="חיפוש כל מניה או קרן סל: שם או סימול" aria-label="חיפוש מניה או קרן" autocomplete="off" value="${esc(UI.sq||'')}"><div class="sres2" id="sres2" hidden></div></div>
 <div class="chips one">${chip('sty','all','הכול')}${chip('sty','stock','מניות')}${chip('sty','etf','קרנות')}<span style="width:10px"></span>${chip('smk','','כל השווקים')}${chip('smk','us','ארה"ב')}${chip('smk','il','ישראל')}</div>
 ${tracked.length?`<div class="grp"><h3>במעקב</h3><small>${tracked.length}</small></div><div class="wl">${tracked.map(secRow).join('')}</div>`:''}
 ${recs.length?`<div class="grp"><h3>מומלצות למעקב</h3><small>הבחירות של הרדאר: מה בחרתי ולמה</small></div>
 <div class="tools"><select data-ui="csort" aria-label="מיון"><option value="fit">הכי מתאים לי</option><option value="y1">תשואה בשנה</option><option value="m1">תשואה בחודש</option><option value="g">צמיחה בהכנסות</option><option value="pe">מכפיל רווח נמוך</option></select>
 ${seg('cview',[['cards','כרטיסים'],['table','טבלה'],['map','מפה']],UI.cview)}<a class="btn ghost" href="#topics">לפי נושא</a></div>
 ${UI.cview==='cards'?`<div class="grid">${recs.map(card).join('')}</div>`:UI.cview==='table'?ctable(recs):cmap(recs)}`:''}
 ${central.length?`<div class="grp"><h3>${ty==='etf'?'קרנות סל מרכזיות':ty==='stock'?'מניות מרכזיות':'מניות וקרנות מרכזיות'}</h3><small>${central.length}, לפי גודל</small></div><div class="wl">${central.map(x=>secRow(x.id)).join('')}</div>`:''}
 ${!tracked.length&&!recs.length&&!central.length?'<p class="empty">אין ניירות שמתאימים לסינון הזה. אפשר לחפש למעלה.</p>':''}
 <p class="note">כל שאר המניות וקרנות הסל בארה"ב נמצאים בחיפוש. בבורסת תל אביב החיפוש מכיר בינתיים רק את המניות שברשימה. קרנות נאמנות ישראליות וקרנות סל של תל אביב עוד לא נכללות, כי אין להן מקור חינמי שאפשר למשוך אוטומטית.</p>`};
""" + h[b:]

# ---------- search in the Stocks tab ----------
rep("/* ---------- search ---------- */", r"""/* ---------- search in the Stocks tab ---------- */
let sHits=[],sHl=0;
const sFind=q=>{q=q.trim();if(!q)return [];const Q=q.toUpperCase(),ql=q.toLowerCase(),seen=new Set(),out=[];
 const push=(o,sc)=>{if(seen.has(o.k))return;seen.add(o.k);out.push({...o,sc})};
 for(const s of R.stocks){const t=s.ticker.toUpperCase();const sc=t===Q?100:t.startsWith(Q)?80:(s.name_en||'').toLowerCase().includes(ql)||(s.name_he||'').includes(q)?60:0;
  if(sc)push({k:s.id,h:'#s-'+s.id,n:nm(s),he:s.name_he,t:s.ticker,ex:s.exchange,ty:'stock',full:1,rec:1},sc+5)}
 for(const x of XD.items){if(x.radar||x.type==='index')continue;const t=x.sym.replace(/\.TA$/,'').toUpperCase();const sc=t===Q||x.sym.toUpperCase()===Q?100:t.startsWith(Q)?80:(x.en||'').toLowerCase().includes(ql)||(x.he||'').includes(q)?60:0;
  if(sc)push({k:x.id,h:pageHref(x.id),n:xName(x),he:x.he,t:x.sym.replace(/\.TA$/,''),ex:x.ex,ty:x.type,full:1},sc+3)}
 const rsym=new Set(R.stocks.map(s=>s.exchange==='TASE'?s.ticker+'.TA':s.ticker));
 for(const r of UNI||[]){if(rsym.has(r[0]))continue;const t=r[0].replace(/\.TA$/,'').toUpperCase();const sc=t===Q?90:t.startsWith(Q)?(70-t.length):(r[1]||'').toLowerCase().includes(ql)||(r[4]||'').includes(q)?(r[1].toLowerCase().startsWith(ql)?50:40):0;
  if(sc)push({k:xid(r[0]),h:'#x-'+encodeURIComponent(r[0]),n:r[1],he:r[4],t:t,ex:r[2],ty:r[3]},sc)}
 return out.sort((a,b)=>b.sc-a.sc).slice(0,14)};
const sDraw=()=>{const box=$('#sres2'),q=$('#sq');if(!box||!q)return;const v=q.value;UI.sq=v;
 if(!v.trim()){box.hidden=true;return}sHits=sFind(v);sHl=0;
 box.innerHTML=sHits.length?sHits.map((r,i)=>`<a href="${r.h}" class="${i===sHl?'on':''}"><span><b dir="auto">${esc(r.n)}</b>${r.he&&r.he!==r.n?` <small>${esc(r.he)}</small>`:''}<br><small><span dir="ltr">${esc(r.t)}</span> · ${esc(r.ex)} · ${r.ty==='etf'?'קרן סל':'מניה'}</small></span><span>${r.rec?'<span class="rec">מומלצת</span>':r.full?'<span class="tag">נתונים מלאים</span>':''}</span></a>`).join('')
  :`<p class="note" style="padding:10px 14px;margin:0">${UNI?'לא מצאתי מניה או קרן בשם הזה.':'טוען את רשימת המניות…'}</p>`;box.hidden=false};
document.addEventListener('input',e=>{if(e.target.id==='sq'){if(!UNI)uniLoad().then(sDraw);sDraw()}});
document.addEventListener('focusin',e=>{if(e.target.id==='sq')uniLoad().then(()=>{if(document.activeElement?.id==='sq')sDraw()})});
document.addEventListener('keydown',e=>{if(e.target.id!=='sq')return;const box=$('#sres2');if(e.key==='Enter'&&sHits[sHl]){e.preventDefault();location.hash=sHits[sHl].h.slice(1)}
 else if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();sHl=(sHl+(e.key==='ArrowDown'?1:-1)+sHits.length)%Math.max(1,sHits.length);[...box.querySelectorAll('a')].forEach((a,i)=>a.classList.toggle('on',i===sHl))}
 else if(e.key==='Escape')box.hidden=true});
document.addEventListener('pointerdown',e=>{if(!e.target.closest('.ssearch')){const b=$('#sres2');if(b)b.hidden=true}});
/* ---------- search ---------- */""")
rep("""if(d.seg){UI[d.seg]=d.v;""", """if(d.sch){UI[d.sch]=d.v;render(true);return}
 if(d.seg){UI[d.seg]=d.v;""")

# ---------- security page pieces ----------
rep("const others_n=s=>{", r"""const RNG=[['1d','יום'],['5d','שבוע'],['1m','חודש'],['3m','רבעון'],['6m','חצי שנה'],['1y','שנה'],['5y','5 שנים'],['10y','10 שנים']];
const RKEY={'1d':'d1','5d':'w1','1m':'m1','3m':'m3','6m':'m6','1y':'y1','5y':'y5','10y':'y10'};
const RLAB={'1d':'ביום המסחר האחרון','5d':'בשבוע האחרון','1m':'בחודש האחרון','3m':'ברבעון האחרון','6m':'בחצי השנה האחרונה','1y':'בשנה האחרונה','5y':'ב-5 השנים האחרונות','10y':'ב-10 השנים האחרונות'};
const benchOf=x=>XD.by[x&&x.ex==='TASE'?'b-ta125':'b-sp500'];
const has10=x=>x&&x.since&&x.since<=new Date(Date.now()-3650*864e5+40*864e5).toISOString().slice(0,10);
const xChart=x=>{if(!x)return '';const rng=UI.xr||'1y',r=(UI.xr==='10y'&&!has10(x))?'5y':rng,b=benchOf(x);
 return `<div class="pxc"><div class="rng" role="group" aria-label="טווח הגרף">${RNG.filter(([k])=>k!=='10y'||has10(x)).map(([k,l])=>`<button data-xr="${k}" aria-pressed="${k===r}">${l}</button>`).join('')}</div>
 <div class="pxr" id="xc-read" aria-live="polite"></div>
 <div class="svgbox" id="xc" data-sym="${esc(x.sym)}" data-r="${r}"><svg role="img" aria-label="גרף מחיר" style="touch-action:pan-y"></svg></div>
 <p class="xsent">${xSent(x,r)}</p>
 <p class="note">הקו הבהיר: המחיר. הקו המקווקו: ${esc(b?.he||'המדד')} באותה תקופה, מותאם לנקודת ההתחלה כדי שאפשר יהיה להשוות. ${r==='1d'||r==='5d'?'נתוני תוך יום מ-Yahoo Finance, באיחור של כ-15 דקות.':'מחירי סגירה מ-Yahoo Finance, בלי דיבידנדים.'}${has10(x)?'':' אין 10 שנות מסחר, ולכן אין טווח של 10 שנים.'}</p></div>`};
const xSent=(x,r)=>{const v=x?.r?.[RKEY[r]],b=benchOf(x),bv=b?.r?.[RKEY[r]];if(v==null)return 'אין מספיק נתונים לטווח הזה.';
 const dir=v>=0?'עלתה':'ירדה',sn=x.type==='etf'?(v>=0?'עלתה':'ירדה'):dir;
 let s=`${RLAB[r]} ${x.type==='etf'?'הקרן':'המניה'} ${sn} ב-<b>${nf(Math.abs(v),1)}%</b>`;
 if(bv!=null&&b){const diff=v-bv;s+=`, לעומת ${bv>=0?'עלייה':'ירידה'} של ${nf(Math.abs(bv),1)}% ב${/^[A-Za-z]/.test(b.he)?'-':''}${esc(b.he)}. ${Math.abs(diff)<1?'כלומר, בערך כמו המדד.':diff>0?`כלומר, ${nf(diff,1)} נקודות אחוז טוב יותר מהמדד.`:`כלומר, ${nf(-diff,1)} נקודות אחוז פחות טוב מהמדד.`}`}else s+='.';return s};
const xSeries=(hd,r,x)=>{if(!hd)return [];const now=Date.now()/1e3,days={'1m':31,'3m':92,'6m':183,'1y':366,'5y':1827,'10y':3653}[r];
 let a=r==='1d'?hd.i:r==='5d'?hd.w:(r==='5y'||r==='10y')?hd.m:hd.d;a=(a||[]).filter(p=>p&&p[1]!=null);
 if(days){const lastT=a.length?a[a.length-1][0]:now,st=lastT-days*864e2;const before=a.filter(p=>p[0]<=st).pop();a=[...(before?[before]:[]),...a.filter(p=>p[0]>st)];
  if(x&&x.p&&x.t){const tt=Date.parse(x.t)/1e3;if(a.length&&tt>a[a.length-1][0]+3600)a=[...a,[tt,x.p]]}}
 return a};
let xcIdx=null;
const drawXc=async()=>{const box=$('#xc');if(!box)return;const sym=box.dataset.sym,r=box.dataset.r,x=XD.sym[sym];const svg=box.querySelector('svg'),rd=$('#xc-read');
 const W=box.clientWidth||600,H=Math.max(220,Math.min(320,W*.5)),m={l:8,r:58,t:14,b:26};svg.setAttribute('viewBox',`0 0 ${W} ${H}`);svg.setAttribute('height',H);
 const b=benchOf(x);const [hd,hb]=await Promise.all([hLoad(sym),b?hLoad(b.sym):null]);if(!box.isConnected)return;svg.replaceChildren();
 const A=xSeries(hd,r,x);if(A.length<2){el('text',{x:W/2,y:H/2,'text-anchor':'middle',fill:'var(--mut)'},svg).textContent=hd?'אין מספיק נתונים לטווח הזה':'טוען את הגרף…';rd.textContent='';if(!hd)setTimeout(drawXc,1500);return}
 let B=xSeries(hb,r,b);const t0=A[0][0],t1=A[A.length-1][0];
 if(B.length>1){const b0=(B.filter(p=>p[0]<=t0).pop()||B[0])[1];B=B.filter(p=>p[0]>=t0-86400*3&&p[0]<=t1+3600).map(([t,v])=>[Math.max(t,t0),A[0][1]*v/b0])}else B=[];
 const vs=[...A,...B].map(p=>p[1]),lo=Math.min(...vs),hi=Math.max(...vs),pad=(hi-lo)*.06||1;const y0=lo-pad,y1=hi+pad;
 const X=t=>m.l+(t-t0)/((t1-t0)||1)*(W-m.l-m.r),Y=v=>m.t+(1-(v-y0)/((y1-y0)||1))*(H-m.t-m.b);
 for(let i=0;i<=3;i++){const v=y0+(y1-y0)*i/3,yy=Y(v);el('line',{x1:m.l,x2:W-m.r,y1:yy,y2:yy,stroke:'var(--line)','stroke-width':1},svg);const tx=el('text',{x:W-m.r+6,y:yy+4,fill:'var(--mut)','font-size':11},svg);tx.textContent=nf(v,v>=100?0:2)}
 const lab=t=>{const d=new Date(t*1e3);return r==='1d'?d.toLocaleTimeString('he-IL',{hour:'2-digit',minute:'2-digit',timeZone:x.ex==='TASE'?'Asia/Jerusalem':'America/New_York'}):r==='5d'||r==='1m'||r==='3m'?`${d.getUTCDate()}.${d.getUTCMonth()+1}`:`${d.getUTCMonth()+1}.${String(d.getUTCFullYear()).slice(2)}`};
 for(const [t,anc] of [[t0,'start'],[t1,'end']]){const tx=el('text',{x:X(t),y:H-6,fill:'var(--mut)','font-size':11,'text-anchor':anc==='start'?'start':'end'},svg);tx.textContent=lab(t)}
 const path=(S,c,dash,w)=>{if(S.length<2)return;el('path',{d:S.map((p,i)=>(i?'L':'M')+X(p[0]).toFixed(1)+','+Y(p[1]).toFixed(1)).join(''),fill:'none',stroke:c,'stroke-width':w,'stroke-dasharray':dash||'','stroke-linejoin':'round'},svg)};
 path(B,'var(--dusk)','5 4',1.6);const up=A[A.length-1][1]>=A[0][1];path(A,up?'var(--up)':'var(--down)','',2.4);
 const dot=el('circle',{r:4,fill:'var(--ink)',cx:-10,cy:-10},svg);const c=xCur(x);
 const show=i=>{const p=A[Math.max(0,Math.min(A.length-1,i))];dot.setAttribute('cx',X(p[0]));dot.setAttribute('cy',Y(p[1]));const ch=(p[1]/A[0][1]-1)*100;
  const d=new Date(p[0]*1e3);rd.textContent=`${r==='1d'||r==='5d'?d.toLocaleString('he-IL',{day:'numeric',month:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'Asia/Jerusalem'}):dt(d.toISOString())}: ${c}${nf(p[1])} (${ch>=0?'+':''}${nf(ch,1)}% מתחילת הטווח)`};
 show(A.length-1);const near=ev=>{const rc=svg.getBoundingClientRect(),xx=(ev.clientX-rc.left)/rc.width*W;let bi=0,bd=1e9;A.forEach((p,i)=>{const dd=Math.abs(X(p[0])-xx);if(dd<bd){bd=dd;bi=i}});return bi};
 svg.onpointermove=ev=>show(near(ev));svg.onpointerdown=ev=>show(near(ev));svg.onpointerleave=()=>show(A.length-1)};
const bigNum=(v,c)=>{if(v==null)return 'אין נתון';const a=Math.abs(v);return c+(a>=1e12?nf(v/1e12,1)+' טריליון':a>=1e9?nf(v/1e9,1)+' מיליארד':nf(v/1e6,0)+' מיליון')};
const xChar=x=>{const P_=x.prof||{},usd=(P_.mcap||0)/(x.ex==='TASE'?3.6:1),rows=[];
 if(x.type==='etf'){rows.push(['סוג','קרן סל']);if(P_.mcap)rows.push(['גודל הקרן',bigNum(P_.mcap,xCur(x))]);if(P_.er!=null)rows.push(['דמי ניהול',nf(P_.er*100,2)+'% בשנה'])}
 else{const pe=P_.pe,rg=P_.rg;const st=pe==null&&rg==null?null:(pe==null||pe>35||(rg??0)>.15)?'צמיחה':(pe<18&&((P_.dy||0)>.02||(rg??0)<.08))?'ערך':'בין צמיחה לערך';
  if(st)rows.push(['סגנון',st+' <small>הערכה לפי מכפיל וצמיחה</small>']);
  if(P_.mcap)rows.push(['גודל',`${bigNum(P_.mcap,xCur(x))} <small>${usd>2e11?'חברה ענקית':usd>1e10?'חברה גדולה':usd>2e9?'חברה בינונית':'חברה קטנה'}</small>`]);
  if(pe!=null)rows.push(['מכפיל רווח',nf(pe,1)]);if(rg!=null)rows.push(['צמיחה בהכנסות',pct(rg*100)+' <small>לעומת שנה קודם</small>'])}
 if(x.vol!=null)rows.push(['תנודתיות',`${x.vol<20?'נמוכה':x.vol<35?'בינונית':'גבוהה'} <small>כ-${nf(x.vol,0)}% בשנה לכל כיוון</small>`]);
 if(P_.dy!=null||P_.mcap)rows.push(['דיבידנד',P_.dy?`כ-${nf(P_.dy*100,1)}% בשנה`:'לא מחלקת']);
 if(P_.beta!=null)rows.push(['בטא',`${nf(P_.beta,2)} <small>${P_.beta>1.2?'זזה יותר מהשוק':P_.beta<.8?'זזה פחות מהשוק':'זזה בערך כמו השוק'}</small>`]);
 return rows.length?`<div class="chr">${rows.map(([l,v])=>`<div><small>${l}</small>${v}</div>`).join('')}</div>`:'<p class="note">עוד אין נתוני אופי לנייר הזה.</p>'};
const reportLinks=(sym,ex,ty,web)=>{const t=sym.replace(/\.TA$/,''),L=[];
 if(ex==='TASE')L.push(['https://maya.tase.co.il/','מאיה, מערכת הדיווחים של הבורסה בתל אביב (מחפשים שם את שם החברה)']);
 else if(ty!=='etf')L.push([`https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${encodeURIComponent(t)}&owner=include&count=40`,'הדוחות ב-SEC (רשות ניירות הערך האמריקאית): 10-K שנתי, 10-Q רבעוני, ולחברות זרות 20-F']);
 if(web&&safeUrl(web))L.push([web,'אתר החברה (בדרך כלל יש בו עמוד "Investors" עם הדוחות והמצגות)']);
 L.push([`https://finance.yahoo.com/quote/${encodeURIComponent(sym)}/financials`,'סיכום הדוחות ב-Yahoo Finance: הכנסות, רווח ומאזן']);
 return `<div class="links">${L.map(([u,l])=>link(u,l)).join('')}</div>`};
const xAbout=(x,s)=>{const P_=x?.prof||{};const sec_=s?.sector_he||x?.sec||SEC_HE[P_.sector]||P_.sector||'';const desc=x?.desc||'';
 return `${sec_?`<p><b>סקטור:</b> ${esc(sec_)}${P_.industry?` <span class="note" dir="ltr">(${esc(P_.industry)})</span>`:''}</p>`:''}
 ${desc?`<p>${esc(desc)}</p>`:''}${s&&!desc?`<p>${esc(oneLine(s))}</p>`:''}
 ${P_.summary?`<details class="sub"><summary>התיאור המלא של החברה (באנגלית, מ-Yahoo Finance)</summary><p dir="ltr" lang="en" style="text-align:left">${esc(P_.summary)}</p></details>`:''}
 <h3 style="margin-top:14px">האופי שלה</h3>${x?xChar(x):'<p class="note">אין נתונים.</p>'}`};
const SEC_HE={'Technology':'טכנולוגיה','Financial Services':'פיננסים','Healthcare':'בריאות','Consumer Cyclical':'צריכה','Consumer Defensive':'צריכה בסיסית','Communication Services':'תקשורת ומדיה','Industrials':'תעשייה','Energy':'אנרגיה','Utilities':'תשתיות חשמל ומים','Real Estate':'נדל"ן','Basic Materials':'חומרי גלם'};
/* a security that is not one of the radar picks, shaped like one so compare works */
const asStock=x=>({id:x.id,ticker:x.sym.replace(/\.TA$/,''),exchange:x.ex,name_en:xName(x),name_he:x.he,currency:x.cur||(x.ex==='TASE'?'ILS':'USD'),price:{value:x.p},
 style:x.type==='etf'?'etf':((x.prof?.pe??99)<18?'value':'growth'),market_cap_text:x.prof?.mcap?bigNum(x.prof.mcap,xCur(x)):null,returns:{m1:x.r?.m1,y1:x.r?.y1,y5:x.r?.y5},
 multiples:{pe:x.prof?.pe,forward_pe:x.prof?.fpe,dividend_yield:x.prof?.dy!=null?x.prof.dy*100:null},_g:x.prof?.rg!=null?x.prof.rg*100:null,_m:null,_x:1});
const anyStock=id=>stockOf(id)||(xOf(id)?asStock(xOf(id)):null);
const xWif=x=>{const amt=+UI.xamt||10000,c=xCur(x),b=benchOf(x),opts=[['3m','לפני רבעון'],['6m','לפני חצי שנה'],['1y','לפני שנה'],['5y','לפני 5 שנים'],['10y','לפני 10 שנים']].filter(([k])=>x.r?.[RKEY[k]]!=null);
 const k=opts.some(o=>o[0]===UI.xwp)?UI.xwp:(opts.find(o=>o[0]==='1y')||opts[0]||[])[0];if(!k)return '<p class="note">אין מספיק היסטוריה לחישוב.</p>';
 const v=amt*(1+x.r[RKEY[k]]/100),bv=b?.r?.[RKEY[k]]!=null?amt*(1+b.r[RKEY[k]]/100):null;
 return `<div class="calc"><label for="xamt">אם השקעת</label><input type="number" id="xamt" min="0" step="1000" value="${esc(amt)}"><select id="xwp">${opts.map(([kk,l])=>`<option value="${kk}"${kk===k?' selected':''}>${l}</option>`).join('')}</select>
 <span>היום היה לך</span><span class="res ${v>=amt?'up':'down'}" dir="ltr">${c}${nf(v,0)}</span>${bv!=null?`<span class="note" style="flex-basis:100%">אותו סכום ב${/^[A-Za-z]/.test(b.he)?'-':''}${esc(b.he)}: ${c}${nf(bv,0)}</span>`:''}</div>
 <p class="note">חישוב לאחור על מחירי סגירה, בלי דיבידנדים, עמלות ומסים. מה שקרה בעבר לא אומר מה יקרה בהמשך.</p>`};
V.xstock=sym=>{const x=XD.sym[sym],id=xid(sym),u=x?null:uniRow(sym);if(!x&&!u&&!UNI){uniLoad().then(()=>{if(location.hash==='#x-'+encodeURIComponent(sym))render(true)})}
 const on=P.stars.includes(id),name=x?xName(x):u?u[1]:sym,he=x?.he||u?.[4]||'',ex=x?.ex||u?.[2]||(sym.endsWith('.TA')?'TASE':''),ty=x?.type||u?.[3]||'stock',t=sym.replace(/\.TA$/,'');
 const sec=(sid,title,sub,body)=>`<details class="sec" data-sec="${sid}"${UI.sec.has(sid)?' open':''}><summary><span>${title}</span>${sub?`<small>${sub}</small>`:''}</summary><div class="body">${body}</div></details>`;
 const lvx=LV.items.filter(i=>{const n=(x?.en||name).split(/[ ,(]/)[0];return n.length>2&&new RegExp('(^|[^A-Za-z])'+n.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'([^A-Za-z]|$)').test(i.t)}).slice(0,10);
 return `<a class="back" href="#candidates">→ מניות וקרנות</a>
 <div class="hero"><h2 dir="auto">${esc(name)}</h2><p class="note"><span dir="ltr">${esc(ex)}: ${esc(t)}</span>${he&&he!==name?` · ${esc(he)}`:''} · ${ty==='etf'?'קרן סל':'מניה'}${on?' · <span class="trk">במעקב</span>':''}</p>
 ${x?`<div class="price" dir="ltr">${xCur(x)}${nf(x.p)} ${x.r?.d1!=null?`<span class="${x.r.d1>=0?'up':'down'}" style="font-size:18px">${sgn(x.r.d1)}</span>`:''}</div><p class="note">מחיר אחרון: ${new Date(x.t).toLocaleString('he-IL',{day:'numeric',month:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'Asia/Jerusalem'})}, מ-Yahoo Finance (באיחור של כ-15 דקות בזמן מסחר).</p>`:''}
 <div class="act"><button class="btn" data-star="${esc(id)}" aria-pressed="${on}">${on?'★ במעקב':'☆ לעקוב'}</button>${x?`<button class="btn ghost" data-cmp="${esc(id)}" aria-pressed="${P.compare.includes(id)}">${P.compare.includes(id)?'בהשוואה':'להשוואה'}</button><button class="btn ghost" data-open="wif">מה אילו</button>`:''}</div></div>
 ${x?xChart(x):`<div class="empty">לנייר הזה עוד אין גרף ונתונים באפליקציה, כי הוא לא ברשימה שמתעדכנת אוטומטית. אפשר לעקוב אחריו כבר עכשיו, ולבקש ממני בצ'אט להוסיף אותו לרשימה. אז יהיו לו גרף, נתונים ואופי כמו לשאר.</div>
  <p class="links">${link('https://finance.yahoo.com/quote/'+encodeURIComponent(sym),'הגרף והנתונים ב-Yahoo Finance')}</p>`}
 ${sec('about',ty==='etf'?'על הקרן':'על החברה והאופי שלה',x?.sec||'',x?xAbout(x,null):'<p class="note">אין עדיין תיאור.</p>')}
 ${sec('reps',ty==='etf'?'מסמכי הקרן':'דוחות כספיים',ex==='TASE'?'מאיה':ty==='etf'?'':'SEC',reportLinks(sym,ex,ty,x?.prof?.web))}
 ${x?sec('wif','מה אילו הייתי משקיע','חישוב לאחור',xWif(x)):''}
 ${x?sec('cmp','השוואה למניות אחרות',others_n({id}),cmpSec(asStock(x))):''}
 ${lvx.length?sec('news','חדשות',`${lvx.length} כותרות`,`<ul class="lv">${lvx.map(lvRow).join('')}</ul>`):''}`};
const others_n=s=>{""")

# compare works for any security
rep("""const cmpSec=s=>{const others=P.compare.filter(id=>id!==s.id).map(stockOf).filter(Boolean).slice(0,2);""",
    """const cmpSec=s=>{const others=P.compare.filter(id=>id!==s.id).map(anyStock).filter(Boolean).slice(0,2);""")
rep("""${others.length<2?`<div class="tools"><label for="cmp-add" class="vh">הוספת מניה להשוואה</label><select id="cmp-add"><option value="">הוספת מניה להשוואה…</option>${R.stocks.filter(x=>x.id!==s.id&&!others.includes(x)).map(x=>`<option value="${esc(x.id)}">${esc(nm(x))} (${esc(x.ticker)})</option>`).join('')}</select></div>""",
    """${others.length<2?`<div class="tools"><label for="cmp-add" class="vh">הוספת מניה להשוואה</label><select id="cmp-add"><option value="">הוספת מניה או קרן להשוואה…</option><optgroup label="מומלצות">${R.stocks.filter(x=>x.id!==s.id&&!others.some(o=>o.id===x.id)).map(x=>`<option value="${esc(x.id)}">${esc(nm(x))} (${esc(x.ticker)})</option>`).join('')}</optgroup><optgroup label="מניות וקרנות מרכזיות">${XD.items.filter(x=>!x.radar&&x.type!=='index'&&x.id!==s.id&&!others.some(o=>o.id===x.id)).map(x=>`<option value="${esc(x.id)}">${esc(xName(x))} (${esc(x.sym)})</option>`).join('')}</optgroup></select></div>""")
rep("""const others_n=s=>{const n=P.compare.filter(id=>id!==s.id&&stockOf(id)).slice(0,2).length;""",
    """const others_n=s=>{const n=P.compare.filter(id=>id!==s.id&&anyStock(id)).slice(0,2).length;""")
rep("""const c=P.compare.filter(id=>R.stocks.some(s=>s.id===id));""", """const c=P.compare.filter(id=>anyStock(id));""")
rep("""if(t.id==='cbar-go'){const cur_=location.hash.startsWith('#s-')?location.hash.slice(3):P.compare[0];UI.sec.add('cmp');UI.goCmp=1;if(location.hash==='#s-'+cur_)render(true);else location.hash='s-'+cur_;return}""",
    """if(t.id==='cbar-go'){const onPage=location.hash.startsWith('#s-')||location.hash.startsWith('#x-');UI.sec.add('cmp');UI.goCmp=1;if(onPage)render(true);else location.hash=pageHref(P.compare[0]).slice(1);return}
 if(d.xr){UI.xr=d.xr;render(true);return}
 if(d.open){UI.sec.add(d.open);render(true);setTimeout(()=>document.querySelector(`details[data-sec="${d.open}"]`)?.scrollIntoView({block:'start'}),30);return}""")
rep("""$('#cbar').hidden=!c.length||location.hash==='#compare'||UI.sec.has('cmp')&&location.hash.startsWith('#s-');""",
    """$('#cbar').hidden=!c.length||location.hash==='#compare'||UI.sec.has('cmp')&&/^#[sx]-/.test(location.hash);""")
# CMPROWS: 'סוג' row for ETFs
rep("""['סוג',s=>(s.style==='growth'?'צמיחה':'ערך')+' · '+mkt(s)]""", """['סוג',s=>(s.style==='etf'?'קרן סל':s.style==='growth'?'צמיחה':'ערך')+' · '+mkt(s)]""", 2)

rep("""x._t.some(t=>s._t.includes(t))).slice(0,3);""", """x._t.some(t=>(s._t||[]).includes(t))).slice(0,3);""")
# what-if inputs on the security page
rep("""document.addEventListener('change',e=>{if(e.target.id==='cmp-add'""",
    """document.addEventListener('change',e=>{if(e.target.id==='xamt'||e.target.id==='xwp'){if(e.target.id==='xamt')UI.xamt=e.target.value;else UI.xwp=e.target.value;UI.sec.add('wif');render(true);return}if(e.target.id==='cmp-add'""")

# radar stock page: new chart (when market data exists), about + reports sections
rep("${pxBlock(s)}", "${(()=>{const x=XD.by[s.id];return x&&(x.spark||[]).length?xChart(x):pxBlock(s)})()}")
rep(""" ${sec('rep','דוחות רבעוניים',""", """ ${sec('about','על החברה והאופי שלה',s.sector_he||'',xAbout(XD.by[s.id],s))}
 ${sec('reps','דוחות כספיים',s.exchange==='TASE'?'מאיה':'SEC',reportLinks(s.exchange==='TASE'?s.ticker+'.TA':s.ticker,s.exchange,'stock',XD.by[s.id]?.prof?.web))}
 ${sec('rep','דוחות רבעוניים',""")

# routing
rep("""else if(h.startsWith('t-')&&TOP[h.slice(2)]){html=V.topic(TOP[h.slice(2)]);nav='stocks'}""",
    """else if(h.startsWith('t-')&&TOP[h.slice(2)]){html=V.topic(TOP[h.slice(2)]);nav='stocks'}
 else if(h.startsWith('x-')){const sym=decodeURIComponent(h.slice(2));const rs=R.stocks.find(s=>(s.exchange==='TASE'?s.ticker+'.TA':s.ticker)===sym);if(rs){location.replace('#s-'+rs.id);return}html=V.xstock(sym);nav='stocks'}""")
# draw the new chart after each render and on resize
rep("""const after=()=>{if(UI.goCmp)""", """const after=()=>{drawXc();if(UI.goCmp)""")
rep("""ro=new ResizeObserver(()=>{drawQ();drawMap();drawPx()});""", """ro=new ResizeObserver(()=>{drawQ();drawMap();drawPx();drawXc()});""")

# refresh market data together with the news
rep("""const lvLoad=async()=>{try{""", """const xLoad=async()=>{try{const r=await fetch('x.json?t='+Date.now(),{cache:'no-store'});if(r.ok&&xApply(await r.json())){for(const k in HC)delete HC[k];if(!busy())render(true)}}catch(e){}};
const lvLoad=async()=>{xLoad();try{""")

open(p, "w", encoding="utf-8").write(h)
print("patched", len(h))
