#!/usr/bin/env python3
"""Round 2 of the GitHub Pages app: one feed screen (Today + News), a pinned
"must know" layer, on-device learning, what-if and compare on the stock page.
Edits site/index.html in place. Usage: patch_v2.py <index.html>"""
import re
import sys

p = sys.argv[1]
h = open(p, encoding="utf-8").read()


def rep(old, new, count=1):
    global h
    n = h.count(old)
    assert n == count, (n, old[:90])
    h = h.replace(old, new)


def cut_between(start, end_marker):
    """Replace from start (inclusive) up to end_marker (exclusive)."""
    global h
    a = h.index(start)
    b = h.index(end_marker, a)
    return a, b


# ---------- nav: 4 tabs ----------
a = h.index('    <a href="#feed" data-v="feed">')
b = h.index('</a>', a) + len('</a>\n')
h = h[:a] + h[b:]
rep("grid-template-columns:repeat(5,1fr)", "grid-template-columns:repeat(4,1fr)")
rep("const GROUP={home:'home',", "const GROUP={feed:'home',home:'home',")

# ---------- styles ----------
rep('.fl{display:grid;',
    '.mk{background:linear-gradient(180deg,rgba(255,210,127,.10),transparent);border:1px solid rgba(255,210,127,.45);border-radius:var(--r);padding:12px 14px}'
    '.mk h3{margin:0 0 8px;color:var(--gold);font-size:16px}.mk .lv{gap:6px}.mk .lvi{background:var(--panel)}'
    '.lvi{position:relative;padding-inline-end:44px}.lvx{position:absolute;top:8px;inset-inline-end:6px;width:32px;height:32px;border-radius:99px;border:1px solid var(--line);background:var(--panel2);color:var(--mut);cursor:pointer;font-size:14px;line-height:1}'
    '.lvx:hover{color:var(--ink)}.lvi.gone{opacity:0;transition:opacity .3s}.lvi .why{color:var(--gold);font-size:12.5px}'
    '.ufeed{display:grid;gap:10px}.ufeed>.fi{margin:0}.more-btn{display:block;margin:14px auto 0}'
    '.sub{margin-top:10px}.sub summary{cursor:pointer;color:var(--sky)}\n'
    '.fl{display:grid;')

# ---------- learning profile + scoring, placed before the live-row helpers ----------
rep("const lvRow=x=>{",
    r"""/* ---------- what I learn about you on this device (localStorage 'radar-learn') ---------- */
const LP=(()=>{let d={};try{d=JSON.parse(localStorage.getItem('radar-learn')||'{}')||{}}catch(e){}
 const o=Object.assign({stk:{},src:{},tp:{},lang:{he:0,en:0},hide:{},open:{},mk:{},n:0},d);const old=Date.now()-14*864e5;
 for(const k of ['hide','open','mk'])for(const [id,t] of Object.entries(o[k]))if(t<old)delete o[k][id];return o})();
const lpSave=()=>{try{localStorage.setItem('radar-learn',JSON.stringify(LP))}catch(e){}};
const bump=(o,k,v)=>{if(!k)return;o[k]=Math.round(Math.max(-6,Math.min(12,(o[k]||0)+v))*100)/100};
const TOPIC_EN={ai:/\bAI\b|artificial intel|chip|semiconductor|Nvidia|data cent/i,defense:/defen[cs]e|drone|military|Pentagon|missile/i,health:/\bFDA\b|drug|biotech|pharma|cancer|health|trial/i,
 finance:/\bbank|insur|fintech|credit card|lender|brokerage/i,energy:/\boil\b|\bgas\b|energy|OPEC|crude|shale/i,consumer:/retail|apparel|consumer|automaker|\bcars?\b|fashion/i,
 infra:/infrastructure|real estate|REIT|construction|power grid|utilit|cooling/i,emerging:/India|Brazil|emerging market|Mexico|Latin America/i,
 macro:/\bFed\b|FOMC|interest rate|inflation|\bCPI\b|recession|\bGDP\b|tariff|yields?\b|jobs report/i,deals:/acqui|merger|buyout|takeover|to buy\b/i,dividends:/dividend|buyback/i};
const lvTp=x=>x._t||(x._t=(()=>{const s=new Set(topicsOf({},x.t));for(const [id,re] of Object.entries(TOPIC_EN))if(re.test(x.t))s.add(id);return [...s]})());
const ageH=x=>(Date.now()-lvT(x.at))/36e5;
const sAff=sid=>(myIds().includes(sid)?4:0)+Math.min(P.views[sid]||0,6)*.35+(LP.stk[sid]||0)*.8+(P.items[sid]||0)*2;
const lvScore=x=>{let s=6*Math.exp(-Math.max(0,ageH(x))/16);
 for(const id of x.sids||[])s+=sAff(id);if((x.sids||[]).length)s+=.8;
 for(const t of lvTp(x))s+=tScore(t)*.4+(LP.tp[t]||0)*.6;
 s+=(LP.src[x.src]||0)*.5;const L=LP.lang,tot=(L.he||0)+(L.en||0);if(tot>=6)s+=((L[x.lang]||0)/tot-.5)*2;
 s+=(x.imp||0)*.7;if(LP.open[x.id])s-=3;return s};
const curMine=f=>!!f.ticker&&myIds().some(id=>stockOf(id)?.ticker===f.ticker);
const curScore=f=>{const a=(Date.now()-ms(f.date)-12*36e5)/36e5;return 6*Math.exp(-Math.max(0,a)/30)+score(f._t,f.id)*.6+(f.importance||0)*1.2+(curMine(f)?4:0)};
const lvOpen=id=>{const x=LV.items.find(i=>i.id===id);if(!x)return;LP.open[id]=Date.now();LP.n++;
 for(const s of x.sids||[])bump(LP.stk,s,1);bump(LP.src,x.src,.5);for(const t of lvTp(x))bump(LP.tp,t,.5);bump(LP.lang,x.lang,1);lpSave()};
const lvHide=(id,btn)=>{const x=LV.items.find(i=>i.id===id);LP.hide[id]=Date.now();LP.n++;
 if(x){for(const s of x.sids||[])bump(LP.stk,s,-.3);bump(LP.src,x.src,-.7);for(const t of lvTp(x))bump(LP.tp,t,-.4)}lpSave();
 const li=btn?.closest('.lvi');if(li){li.classList.add('gone');setTimeout(()=>li.remove(),320)}
 toast('הסתרתי את הכותרת. מעכשיו אראה פחות כותרות כאלה.')};
const lvRow=x=>{""")

# live row: track opens, add hide button
rep("""${u?`<a href="${esc(u)}" target="_blank" rel="noopener"${en?' dir="ltr" lang="en"':''}>${esc(x.t)}</a>`:`<b>${esc(x.t)}</b>`}""",
    """${u?`<a href="${esc(u)}" target="_blank" rel="noopener" data-lvo="${esc(x.id)}"${en?' dir="ltr" lang="en"':''}>${esc(x.t)}</a>`:`<b>${esc(x.t)}</b>`}<button class="lvx" data-lvhide="${esc(x.id)}" aria-label="פחות מעניין, להסתיר">✕</button>""")
rep("""${en?'<span class="tag">באנגלית</span>':''}</div></li>`};""",
    """${en?'<span class="tag">באנגלית</span>':''}${x.cov>2?`<span class="why">${x.cov} מקורות מדווחים</span>`:''}</div></li>`};""")

# ---------- must know ----------
rep("V.home=()=>{",
    r"""const mustKnow=()=>{const out=[],now=Date.now(),ids=new Set(myIds()),hhm=t=>new Date(t).toLocaleTimeString('he-IL',{hour:'2-digit',minute:'2-digit',timeZone:'Asia/Jerusalem'});
 for(const mid of ['sp500','ndx','ta35','ta125']){const q=LV.quotes['mk-'+mid],m=mkOf(mid);if(!q||q.chg==null||!m||now-lvT(q.t)>30*36e5)continue;const a=Math.abs(q.chg);
  if(a>=1.5)out.push({id:'q-'+mid+'-'+String(q.t).slice(0,10),imp:5+Math.min(2,a/2),at:lvT(q.t),html:`<b>${esc(m.name_he)} ${q.chg>0?'עלה':'ירד'} ב-${nf(a,1)}%</b> ביום המסחר האחרון (נכון ל-${hhm(q.t)}). תנועה חריגה של כל השוק.`,href:'#markets'})}
 for(const s of R.stocks){const q=LV.quotes[s.id];if(!q||q.chg==null||now-lvT(q.t)>30*36e5)continue;const a=Math.abs(q.chg),mine=ids.has(s.id);
  if(a>=(mine?4:7))out.push({id:'q-'+s.id+'-'+String(q.t).slice(0,10),imp:mine?4.6:4.1,at:lvT(q.t),html:`<b>${nmh(s)} ${q.chg>0?'זינקה':'צנחה'} ב-${nf(a,1)}%</b> ביום המסחר האחרון${mine?', והיא במעקב שלך':''}.`,href:'#s-'+s.id})}
 const picked=[];const tok=t=>new Set(String(t).toLowerCase().match(/[a-z0-9\u0590-\u05ff]{3,}/g)||[]);
 for(const x of LV.items){if((x.imp||0)<4||ageH(x)>30||LP.hide[x.id])continue;const tk=tok(x.t);
  if(picked.some(p=>{let n=0;for(const w of tk)if(p.has(w))n++;return n>=3}))continue;picked.push(tk);
  out.push({id:x.id,imp:x.imp+((x.sids||[]).some(i=>ids.has(i))?1:0),at:lvT(x.at),x})}
 const y=new Date(now-36e5*36).toISOString().slice(0,10);
 for(const f of R.feed)if((f.importance||0)>=3&&String(f.date)>=y)out.push({id:'f-'+f.id,imp:4,at:ms(f.date),f});
 return out.filter(o=>!LP.mk[o.id]).sort((a,b)=>b.imp-a.imp||b.at-a.at).slice(0,4)};
const mkRow=o=>o.x?lvRow(o.x).replace(/<button class="lvx"[^>]*>✕<\/button>/,`<button class="lvx" data-mkok="${esc(o.id)}" aria-label="ראיתי, להסיר מהרשימה">✓</button>`)
 :o.f?`<li class="lvi"><a href="${esc(safeUrl(o.f.url)||'#home')}" target="_blank" rel="noopener">${esc(o.f.title_he)}</a><button class="lvx" data-mkok="${esc(o.id)}" aria-label="ראיתי, להסיר מהרשימה">✓</button><div class="lvm"><span>${dt(o.f.date)}</span><span>· ${esc(o.f.source||'')}</span><span class="tag hot">${esc(o.f.kind_he||'')}</span></div></li>`
 :`<li class="lvi"><a href="${esc(o.href)}">${o.html}</a><button class="lvx" data-mkok="${esc(o.id)}" aria-label="ראיתי, להסיר מהרשימה">✓</button></li>`;
const feedAll=()=>{const ids=new Set(myIds()),ff=UI.hf||'fit',pin=new Set(mustKnow().map(o=>o.id));
 const mkOfCur=f=>f.market_he==='ישראל'?'il':f.market_he==='ארה"ב'?'us':'em';
 let L=[...LV.items.filter(x=>!LP.hide[x.id]&&!pin.has(x.id)).map(x=>({k:'lv',x,at:lvT(x.at),s:lvScore(x),mine:(x.sids||[]).some(i=>ids.has(i)),mk:x.mk})),
  ...R.feed.filter(f=>P.items[f.id]!==-1&&!pin.has('f-'+f.id)).map(f=>({k:'cur',x:f,at:ms(f.date)+12*36e5,s:curScore(f),mine:curMine(f),mk:mkOfCur(f)}))];
 if(ff==='mine')L=L.filter(o=>o.mine);else if(ff==='il'||ff==='us')L=L.filter(o=>o.mk===ff);
 return L.sort(ff==='new'?(a,b)=>b.at-a.at:(a,b)=>b.s-a.s)};
const feedBlock=()=>{const L=feedAll(),n=UI.hn||20,ff=UI.hf||'fit';
 return `<section class="blk" id="feedblk"><div class="bh"><h3>${learned()||LP.n?'הפיד שלך':'חדשות ועדכונים'}</h3></div>
 <div class="chips one">${seg('hf',[['fit','בשבילך'],['new','הכי חדש'],['mine','המניות שלי'],['il','ישראל'],['us','ארה"ב']],ff)}</div>
 ${L.length?`<div class="ufeed">${L.slice(0,n).map(o=>o.k==='lv'?`<ul class="lv">${lvRow(o.x)}</ul>`:feedItem(o.x)).join('')}</div>
 ${L.length>n?`<button class="btn more-btn" id="hmore">להציג עוד (${L.length-n})</button>`:''}`
 :`<p class="empty">${ff==='mine'?'אין כרגע ידיעות על המניות שבמעקב שלך. ☆ על מניה מוסיף אותה.':'אין כרגע ידיעות שמתאימות לסינון הזה.'}</p>`}
 <p class="note">${ff==='fit'?'הסדר לומד ממה שאתה פותח, מסמן בכוכב, מסמן "מעניין" או מסתיר ב-✕, ונשמר רק במכשיר הזה. ':''}${LV.gen?`איסוף אחרון: ${lvAgo(LV.gen)}.`:''}</p></section>`};
V.home=()=>{""")

# ---------- home: replace body ----------
a = h.index("V.home=()=>{")
b = h.index("const learnedPanel=", a)
old_home = h[a:b]
new_home = r"""V.home=()=>{const d=new Date(),hr=d.getHours();const hi=hr<5?'לילה טוב':hr<12?'בוקר טוב':hr<17?'צהריים טובים':hr<21?'ערב טוב':'לילה טוב';
 const cs=R.stocks.slice().sort((a,b)=>score(b._t,b.id)-score(a._t,a.id)).filter(s=>P.items[s.id]!==-1&&!myIds().includes(s.id)).slice(0,6);
 const mine=myIds().map(stockOf);const mk=mustKnow();
 return `<section class="hello"><p class="date">יום ${DAYS[d.getDay()]}, ${d.getDate()} ${MON_L[d.getMonth()]}</p><h2>${hi}</h2></section>
 ${alertTop()}
 <section class="blk"><div class="bh"><h3>השווקים</h3>${seg('mper',[['m1','חודש'],['y1','שנה'],['y5','5 שנים']],UI.mper)}</div>
  ${rail('rail-mk',R.markets.map(mktCard).join(''),'mk')}</section>
 ${mk.length?`<section class="blk mk"><h3>חייב לדעת</h3><ul class="lv">${mk.map(mkRow).join('')}</ul><p class="note" style="margin:6px 0 0">תנועות חריגות בשוק ובמניות שלך, וידיעות שהרבה מקורות מדווחים עליהן. ✓ מסיר מהרשימה.</p></section>`:''}
 ${mine.length?`<section class="blk"><div class="bh"><h3>המניות שלי</h3><a href="#mine">הכול</a></div><div class="wl">${mine.map(watchRow).join('')}</div>${pfMini()}</section>`:''}
 ${feedBlock()}
 <section class="blk"><div class="bh"><h3>${learned()?'מניות שאולי יתאימו לך':'מועמדי השבוע'}</h3>${railNav('rail-c')}</div>
  ${rail('rail-c',cs.map(card).join(''))}
  <p class="note"><a href="#candidates">לכל המניות, לטבלה ולמפה</a></p></section>
 <section class="blk"><div class="bh"><h3>מה מעניין אותך?</h3></div><p class="note" style="margin:0">סמן נושאים, והפיד יסתדר לפיהם.</p>
  <div class="chips">${TOPICS.map(t=>`<button class="chip like" data-topic="${t.id}" aria-pressed="${P.topics[t.id]===1}">${esc(t.name)}</button>`).join('')}</div>
  <details><summary>מה למדתי עליך עד עכשיו</summary><div class="body" id="learned">${learnedPanel()}</div></details></section>`};
"""
h = h[:a] + new_home + h[b:]
# old feed route shows the home screen
a = h.index("V.feed=()=>{")
b = h.index("V.markets=", a)
h = h[:a] + "V.feed=()=>V.home();\n" + h[b:]
rep("h:'#feed',t:f.title_he", "h:'#home',t:f.title_he")

# ---------- learned panel: per-device learning ----------
rep("""const where=mode==='db'?""", """const lpTop=Object.entries(LP.stk).filter(([id,v])=>v>0&&stockOf(id)).sort((a,b)=>b[1]-a[1]).slice(0,4).map(([id])=>nmh(stockOf(id)));
 const lpSrc=Object.entries(LP.src).filter(([,v])=>v>=1).sort((a,b)=>b[1]-a[1]).slice(0,3).map(([s])=>esc(s));
 const lpLine=LP.n?`<p class="note">מהכותרות שפתחת (${LP.n} פעולות)${lpTop.length?`, אתה קורא הכי הרבה על ${lpTop.join(', ')}`:''}${lpSrc.length?`, ובעיקר מ-${lpSrc.join(', ')}`:''}.</p>`:'';
 const where=mode==='db'?""")
rep("""'הסימונים נשמרים רק בדפדפן הזה, ואני לא רואה אותם. כדי שאלמד מהם, כתוב לי בצ\\'אט מה מעניין אותך.'""",
    """'הכול נשמר רק במכשיר הזה. מי שפותח את האפליקציה בטלפון אחר מקבל פיד משלו.'""")
rep("""<p class="note">${where}</p>${learned()?""", """${lpLine}<p class="note">${where}</p>${learned()||LP.n?""")
rep("""if(t.id==='dlg-yes'){P={items:{},topics:{},stars:[],views:{},compare:P.compare};save();""",
    """if(t.id==='dlg-yes'){P={items:{},topics:{},stars:[],views:{},compare:P.compare};save();for(const k of ['stk','src','tp','hide','open','mk'])LP[k]={};LP.lang={he:0,en:0};LP.n=0;lpSave();""")

# ---------- events ----------
rep("""document.addEventListener('click',e=>{const t=e.target.closest('button,[data-go]');if(!t)return;const d=t.dataset;""",
    """document.addEventListener('click',e=>{const o=e.target.closest('a[data-lvo]');if(o)lvOpen(o.dataset.lvo)},true);
document.addEventListener('click',e=>{const t=e.target.closest('button,[data-go]');if(!t)return;const d=t.dataset;
 if(d.lvhide){e.stopPropagation();lvHide(d.lvhide,t);return}
 if(d.mkok){e.stopPropagation();LP.mk[d.mkok]=Date.now();lpSave();render(true);return}
 if(t.id==='hmore'){UI.hn=(UI.hn||20)+20;render(true);return}
 if(t.id==='cbar-go'){const cur_=location.hash.startsWith('#s-')?location.hash.slice(3):P.compare[0];UI.sec.add('cmp');UI.goCmp=1;if(location.hash==='#s-'+cur_)render(true);else location.hash='s-'+cur_;return}""")
rep("""if(d.seg){UI[d.seg]=d.v;render(true);return}""", """if(d.seg){UI[d.seg]=d.v;if(d.seg==='hf')UI.hn=20;render(true);return}""")
# opening "why it matters" on a story teaches the topic
rep("""if(d.more){e.stopPropagation();const m=document.getElementById(d.more);if(m){m.hidden=!m.hidden;""",
    """if(d.more){e.stopPropagation();const m=document.getElementById(d.more);if(m){m.hidden=!m.hidden;if(!m.hidden){const f=R.feed.find(x=>'m-'+x.id===d.more);if(f){for(const tp of f._t)bump(LP.tp,tp,.3);LP.n++;lpSave()}}""")

# ---------- compare bar -> stock page ----------
rep("""<a class="btn pri" href="#compare">להשוואה</a></div>""", """<button class="btn pri" id="cbar-go">להשוואה</button></div>""")
rep("""$('#cbar').hidden=!c.length||location.hash==='#compare';""", """$('#cbar').hidden=!c.length||location.hash==='#compare'||UI.sec.has('cmp')&&location.hash.startsWith('#s-');""")

# ---------- compare table reused on the stock page ----------
a = h.index("V.compare=()=>{")
rows_start = h.index(" const rows=[['מחיר'", a)
rows_end = h.index("]];", rows_start) + 3
rows_code = h[rows_start:rows_end]
cmp_fn = "const CMPROWS=(()=>{" + rows_code.replace(" const rows=", "return ") + "})();\n" + \
    r"""const cmpTable=(ss,fixed)=>`<div class="scroll"><table><thead><tr><th></th>${ss.map(s=>`<th><a href="#s-${esc(s.id)}">${nmh(s)}</a>${s.id===fixed?'':`<br><button class="btn" data-cmp="${esc(s.id)}" aria-pressed="true">הסרה</button>`}</th>`).join('')}</tr></thead><tbody>
 ${CMPROWS.map(([l,f,g,dir])=>{let best=null;if(g&&ss.length>1){const vs=ss.map(g).filter(v=>v!=null);if(vs.length>1)best=dir>0?Math.max(...vs):Math.min(...vs)}
  return `<tr><th>${l}</th>${ss.map(s=>`<td class="${best!=null&&g(s)===best?'best':''}">${f(s)}</td>`).join('')}</tr>`}).join('')}</tbody></table></div>`;
const cmpSec=s=>{const others=P.compare.filter(id=>id!==s.id).map(stockOf).filter(Boolean).slice(0,2);const ss=[s,...others];
 const sug=R.stocks.filter(x=>x.id!==s.id&&!others.includes(x)&&x._t.some(t=>s._t.includes(t))).slice(0,3);
 return `${others.length?cmpTable(ss,s.id)+'<p class="note">בירוק: הנתון הטוב ביותר בכל שורה.</p>':`<p class="note">בחר עד 2 מניות להשוות אליהן את ${nmh(s)}.</p>`}
 ${others.length<2?`<div class="tools"><label for="cmp-add" class="vh">הוספת מניה להשוואה</label><select id="cmp-add"><option value="">הוספת מניה להשוואה…</option>${R.stocks.filter(x=>x.id!==s.id&&!others.includes(x)).map(x=>`<option value="${esc(x.id)}">${esc(nm(x))} (${esc(x.ticker)})</option>`).join('')}</select></div>
 ${sug.length&&!others.length?`<div class="chips">${sug.map(x=>`<button class="chip" data-cmp="${esc(x.id)}" aria-pressed="false">${nmh(x)}</button>`).join('')}</div>`:''}`:''}`};
const wifAll=(mo,amt)=>{const rows=R.stocks.map(x=>({x,w:wifCalc(x,mo,amt)})).sort((a,b)=>(b.w.ok?b.w.r:-1e9)-(a.w.ok?a.w.r:-1e9));
 return `<div class="scroll"><table class="stack"><thead><tr><th>מניה</th><th>שווה היום</th><th>שינוי</th><th>המדד באותה תקופה</th></tr></thead><tbody>${rows.map(({x,w})=>`<tr><td><a href="#s-${esc(x.id)}">${nmh(x)}</a></td><td dir="ltr">${w.ok?cur(x.currency)+nf(w.v,0):'אין נתון'}</td><td>${w.ok?pct(w.r):'<span class="note">ההיסטוריה קצרה יותר</span>'}</td><td>${w.ok&&w.br!=null?pct(w.br)+' <span class="note">'+esc(benchName(x))+'</span>':'אין נתון'}</td></tr>`).join('')}</tbody></table></div><p class="note">הסכום במטבע של כל מניה. בלי דיבידנדים, עמלות ומסים.</p>`};
"""
h = h[:a] + cmp_fn + h[a:]

# stock page: compare section after what-if; what-if gets the all-stocks table
rep("""  <p class="note"><a href="#whatif">מחשבון מלא שמשווה את כל המניות</a></p>`)}""",
    """  <details class="sub" id="wif-sub"><summary>אותו סכום בכל המניות באתר</summary><div id="wif-all"></div></details>`)}
 ${sec('cmp','השוואה למניות אחרות',others_n(s),cmpSec(s))}""")
rep("V.stock=s=>{", "const others_n=s=>{const n=P.compare.filter(id=>id!==s.id&&stockOf(id)).slice(0,2).length;return n?`מול ${n} ${n===1?'מניה':'מניות'}`:'עד 2 מניות'};\nV.stock=s=>{")
# calc fills the all-stocks table when open
rep("""o.textContent=w.res;o.className='res '+(w.r==null?'':w.r>=0?'up':'down');$('#amt-b').textContent=w.b;$('#amt-n').textContent=w.n};""",
    """o.textContent=w.res;o.className='res '+(w.r==null?'':w.r>=0?'up':'down');$('#amt-b').textContent=w.b;$('#amt-n').textContent=w.n;
 const wa=$('#wif-all');if(wa&&$('#wif-sub')?.open)wa.innerHTML=wifAll(+UI.wmo,+UI.amt||0)};""")
rep("""if(d.open){if(id==='rep')drawQ();if(id==='wif')calc()}},true);""",
    """if(d.open){if(id==='rep')drawQ();if(id==='wif')calc()}},true);
document.addEventListener('toggle',e=>{if(e.target.id==='wif-sub'&&e.target.open)calc()},true);""")
# scroll to the compare section when arriving from the compare bar
rep("""const after=()=>{drawQ();""", """const after=()=>{if(UI.goCmp){UI.goCmp=0;setTimeout(()=>document.querySelector('details[data-sec="cmp"]')?.scrollIntoView({block:'start'}),30)}drawQ();""")
# select to add a stock to the comparison
rep("""document.addEventListener('change',e=>{if(toolChange(e))return;""",
    """document.addEventListener('change',e=>{if(e.target.id==='cmp-add'&&e.target.value){UI.sec.add('cmp');toggleCmp(e.target.value);return}if(toolChange(e))return;""")

# ---------- "more" menu: what-if and compare now live on the stock page ----------
rep("""['whatif','מה אילו','כמה היה שווה היום סכום שהיה מושקע בעבר, מול המדד'],['compare','השוואה','עד 3 מניות זו לצד זו, עם הנתון הטוב בכל שורה'],""", "")
rep("""<p class="lead">כל שאר הכלים של הרדאר.</p>""",
    """<p class="lead">כל שאר הכלים של הרדאר. "מה אילו" ו"השוואה" נמצאים עכשיו בדף של כל מניה.</p>""")

# live data arriving should not reset "show more"
open(p, "w", encoding="utf-8").write(h)
print("patched", len(h))
