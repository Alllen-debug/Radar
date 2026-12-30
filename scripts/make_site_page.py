#!/usr/bin/env python3
"""Builds site/index.html for GitHub Pages from the Claude artifact's index.html.
Adds: live news (live.json, refreshed every few minutes), live prices, the
"updated X minutes ago" line based on the news server, install-as-app support
(manifest + service worker). Usage: make_site_page.py <artifact index.html> <out>"""
import sys

src, out = sys.argv[1], sys.argv[2]
h = open(src, encoding="utf-8").read()


def rep(old, new, count=1):
    global h
    n = h.count(old)
    assert n == count, (n, old[:80])
    h = h.replace(old, new)


# ---- head: app manifest, icons, phone app look ----
rep('<title>רדאר השקעות</title>',
    '<title>רדאר השקעות</title>\n'
    '<link rel="manifest" href="manifest.webmanifest">\n'
    '<meta name="theme-color" content="#0b1626">\n'
    '<link rel="icon" href="icon-32.png" sizes="32x32">\n'
    '<link rel="apple-touch-icon" href="icon-180.png">\n'
    '<meta name="apple-mobile-web-app-capable" content="yes">\n'
    '<meta name="mobile-web-app-capable" content="yes">\n'
    '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n'
    '<meta name="apple-mobile-web-app-title" content="רדאר">')

# ---- styles for live headlines ----
rep('.fl{display:grid;',
    '.lv{list-style:none;margin:0;padding:0;display:grid;gap:8px}'
    '.lvi{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:11px 14px}'
    '.lvi>a{color:var(--ink);text-decoration:none;font-weight:500;line-height:1.45;display:block}'
    '.lvi>a:hover{text-decoration:underline}.lvi>a[dir=ltr]{text-align:left}'
    '.lvm{display:flex;flex-wrap:wrap;gap:4px 8px;align-items:center;margin-top:5px;color:var(--mut);font-size:12.5px}'
    '.lvm .tag{margin:0}.lvi.nw{border-color:var(--sky)}.lvh{margin:16px 0 8px;font-size:15px;color:var(--mut)}\n'
    '.fl{display:grid;')

# ---- data file loaded before the page script (first paint; fetch refreshes it) ----
rep('<script src="data.js"></script>', '<script src="data.js"></script>\n<script src="live.js"></script>')

# ---- live module, right after R is defined ----
rep("const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];",
    r"""const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
/* ---------- live news and prices from the news server (live.json) ---------- */
const LV={gen:null,items:[],quotes:{},status:{},sig:'',first:null};
const lvT=s=>Date.parse(s||'');
const lvAgo=s=>{const m=Math.max(0,Math.round((Date.now()-lvT(s))/60000));return !isFinite(m)?'':m<1?'עכשיו':m<60?`לפני ${m} דק'`:m<1440?`לפני ${Math.round(m/60)} שע'`:`לפני ${Math.round(m/1440)} ימים`};
const lvApply=d=>{if(!d||!Array.isArray(d.items))return false;const sig=d.generated+'|'+d.items.length+'|'+(d.items[0]?.id||'');if(sig===LV.sig)return false;
 LV.sig=sig;LV.gen=d.generated;LV.items=d.items;LV.quotes=d.quotes||{};LV.status=d.status||{};if(LV.first==null)LV.first=d.generated;
 for(const s of R.stocks){const q=LV.quotes[s.id];if(!q||!(q.p>0))continue;const qd=String(q.t||'').slice(0,10);if(s.price?.as_of&&qd<s.price.as_of)continue;
  const tm=new Date(q.t).toLocaleTimeString('he-IL',{hour:'2-digit',minute:'2-digit',timeZone:'Asia/Jerusalem'});
  s.price={...(s.price||{}),value:q.p,as_of:qd,source_url:q.url||s.price?.source_url,note_he:`מחיר אחרון מ-${q.src||'Yahoo Finance'}, ${dt(qd)} ${tm}${q.chg!=null?`, שינוי של ${q.chg>0?'+':''}${q.chg}% מהסגירה הקודמת`:''}. יכול להיות באיחור של כ-15 דקות.`};
  s._lchg=q.chg??null}
 for(const m of R.markets){const q=LV.quotes['mk-'+m.id];if(q&&q.p>0&&String(q.t).slice(0,10)>=String(m.as_of||'').slice(0,10)){m.level=q.p;m.as_of=String(q.t).slice(0,10)}}
 return true};""")

# day change: use the live quote's change when there is one
rep("const dayChg=s=>{", "const dayChg=s=>{if(s._lchg!=null)return s._lchg;")

# ---- helpers that need P / stockOf: placed before V.home ----
rep("V.home=()=>{",
    r"""const lvRow=x=>{const st=(x.sids||[]).map(stockOf).filter(Boolean),u=safeUrl(x.url),en=x.lang==='en';
 return `<li class="lvi${LV.first&&x.seen>LV.first?' nw':''}">${u?`<a href="${esc(u)}" target="_blank" rel="noopener"${en?' dir="ltr" lang="en"':''}>${esc(x.t)}</a>`:`<b>${esc(x.t)}</b>`}
 <div class="lvm"><span>${lvAgo(x.at)}</span><span>· ${esc(x.src)}</span>${x.kind==='filing'?'<span class="tag hot">דיווח רשמי</span>':''}${st.map(s=>`<a class="tag" href="#s-${esc(s.id)}" dir="ltr">${esc(s.ticker)}</a>`).join('')}${en?'<span class="tag">באנגלית</span>':''}</div></li>`};
const lvMine=()=>{const ids=new Set(myIds());return LV.items.filter(x=>(x.sids||[]).some(i=>ids.has(i)))};
const lvFor=sid=>LV.items.filter(x=>(x.sids||[]).includes(sid));
const lvTop=n=>{const ids=new Set(myIds()),cut=Date.now()-36*3600e3;const rank=x=>(lvT(x.at)>cut?2:0)+((x.sids||[]).some(i=>ids.has(i))?2:0)+((x.sids||[]).length?1:0)+(LV.first&&x.seen>LV.first?1:0);
 return LV.items.slice(0,200).map((x,i)=>({x,r:rank(x)-i/400})).sort((a,b)=>b.r-a.r).slice(0,n).map(o=>o.x)};
V.home=()=>{""")

# home: a live headlines block after the markets rail
rep("""  ${rail('rail-mk',R.markets.map(mktCard).join(''),'mk')}</section>""",
    """  ${rail('rail-mk',R.markets.map(mktCard).join(''),'mk')}</section>
 ${LV.items.length?`<section class="blk"><div class="bh"><h3>מבזקים מהשעות האחרונות</h3><a href="#feed">לכל המבזקים</a></div><ul class="lv">${lvTop(6).map(lvRow).join('')}</ul></section>`:''}""")

# feed: two views, live headlines (default) and the picked stories
rep("V.feed=()=>{const list=",
    r"""V.feed=()=>{const fv=UI.fv||'live';const top=`<h2>חדשות והזדמנויות</h2><div class="chips one">${seg('fv',[['live','מבזקים חיים'],['picked','ידיעות שבחרתי']],fv)}</div>`;
 if(fv==='live'){const lf=UI.lf||'all';const ids=new Set(myIds());
  const list=LV.items.filter(x=>lf==='all'||(lf==='mine'?(x.sids||[]).some(i=>ids.has(i)):lf==='stocks'?(x.sids||[]).length:x.mk===lf)).slice(0,80);
  const off=LV.status?.['SEC EDGAR']?.off;
  return `${top}<p class="lead">כותרות שנאספות לבד כל 20 דקות בערך מ-Google News, Yahoo Finance, גלובס${off?'':' ודיווחים רשמיים ל-SEC'}. אלה כותרות בלבד, בלי ההסבר שלי, אז כדאי לפתוח את המקור לפני שמחליטים משהו.</p>
  <div class="chips one">${seg('lf',[['all','הכול'],['mine','המניות שלי'],['stocks','מניות ברדאר'],['il','ישראל'],['us','ארה"ב']],lf)}</div>
  ${list.length?`<ul class="lv">${list.map(lvRow).join('')}</ul>`:`<p class="empty">${LV.items.length?'אין כרגע מבזקים שמתאימים לסינון הזה.':'עוד לא נאספו מבזקים. הם יופיעו כאן אחרי ההרצה הראשונה של שרת החדשות.'}</p>`}
  ${LV.gen?`<p class="note">איסוף אחרון: ${lvAgo(LV.gen)}.</p>`:''}`}
 const list=""")
rep("""return `<h2>חדשות והזדמנויות</h2><p class="lead">ידיעות מהשבועות""", """return `${top}<p class="lead">ידיעות מהשבועות""")

# stock page: live headlines on top of the picked news
rep("nn=(s.news||[]).length+fsx.length;", "lvs=lvFor(s.id),nn=(s.news||[]).length+fsx.length+lvs.length;")
rep("""${sec('news','חדשות',nn?`${nn} ידיעות`:'',`${(s.news||[])""",
    """${sec('news','חדשות',nn?`${nn} ידיעות`:'',`${lvs.length?`<h4 class="lvh">מבזקים אחרונים</h4><ul class="lv">${lvs.slice(0,12).map(lvRow).join('')}</ul><h4 class="lvh">ידיעות שבחרתי</h4>`:''}${(s.news||[])""")

# ---- "updated X ago" line: news server time first ----
start = h.index('/* שורת "עודכן לפני"')
end = h.index("render();\ninitPrefs();", start)
h = h[:start] + r"""/* שורת "עודכן לפני": זמן האיסוף האחרון של שרת החדשות, וכפתור לטעינה מחדש */
const hhmmJ=d=>d.toLocaleTimeString('he-IL',{hour:'2-digit',minute:'2-digit',timeZone:'Asia/Jerusalem'});
const freshDraw=()=>{const box=$('#fresh'),t=$('#fresh-t');if(!box||!t)return;const g=lvT(LV.gen||String(R.generated||'').replace(/Z?$/,'Z').replace('ZZ','Z'));
 if(!isFinite(g)){box.hidden=true;return}const m=Math.max(0,Math.round((Date.now()-g)/60000));
 const ago=m<1?'ממש עכשיו':m<60?`לפני ${m} דקות`:m<1440?`לפני ${Math.round(m/60)} שעות`:`לפני ${Math.round(m/1440)} ימים`;
 t.innerHTML=LV.gen?`חדשות ומחירים עודכנו <b>${ago}</b> (${hhmmJ(new Date(g))}) · ניתוחים מ-${dt(R.generated)}`:`הנתונים עודכנו <b>${ago}</b> (${dt(R.generated)}, ${hhmmJ(new Date(g))})`;
 box.classList.toggle('old',m>(LV.gen?90:36*60))};
const busy=()=>{const a=document.activeElement;return (a&&/^(INPUT|SELECT|TEXTAREA)$/.test(a.tagName))||!$('#dlg').hidden||!$('#pfdlg').hidden};
let lvPending=false;
const lvLoad=async()=>{try{const r=await fetch('live.json?t='+Date.now(),{cache:'no-store'});if(!r.ok)return;const d=await r.json();
 if(lvApply(d)){if(busy())lvPending=true;else render(true)}}catch(e){}finally{freshDraw()}};
document.addEventListener('focusout',()=>{if(lvPending)setTimeout(()=>{if(lvPending&&!busy()){lvPending=false;render(true)}},300)});
setInterval(freshDraw,60000);setInterval(()=>{if(!document.hidden)lvLoad()},4*60000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)lvLoad()});addEventListener('online',lvLoad);
$('#fresh-r').addEventListener('click',()=>{const u=new URL(location.href);u.searchParams.set('r',Date.now().toString(36));location.replace(u.toString())});
""" + h[end:]
rep("render();\ninitPrefs();", "lvApply(window.RADAR_LIVE);freshDraw();\nrender();\nlvLoad();\ninitPrefs();")

# ---- install as an app: Android/desktop Chrome prompt, iPhone instructions ----
rep("const desk=await window.claude?.use?.('desktop');if(!desk)return;",
    r"""const desk=await window.claude?.use?.('desktop');if(!desk){
  const b=$('#inst'),alone=matchMedia('(display-mode: standalone)').matches||navigator.standalone;if(alone||!b)return;
  let ev=null;addEventListener('beforeinstallprompt',e=>{e.preventDefault();ev=e;b.textContent='התקנה כאפליקציה';b.hidden=false});
  addEventListener('appinstalled',()=>{b.hidden=true;toast('האפליקציה הותקנה. אפשר לפתוח אותה ממסך הבית.')});
  if(/iphone|ipad|ipod/i.test(navigator.userAgent)){b.textContent='הוספה למסך הבית';b.hidden=false}
  b.onclick=()=>{if(ev){ev.prompt();ev.userChoice.finally(()=>{ev=null;b.hidden=true});return}
   toast('באייפון: פותחים את האתר ב-Safari, לוחצים על כפתור השיתוף (ריבוע עם חץ למעלה), בוחרים "הוספה למסך הבית" ולוחצים "הוסף".')};
  return}""")

# ---- service worker ----
rep("</script>\n</body>", """</script>
<script>if('serviceWorker' in navigator&&location.protocol==='https:')addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(()=>{}));</script>
</body>""") if "</script>\n</body>" in h else None

open(out, "w", encoding="utf-8").write(h)
print("wrote", out, len(h))
