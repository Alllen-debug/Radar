#!/usr/bin/env python3
"""Radar news fetcher: collects fresh headlines and prices for the stocks in
site/data.js from free public feeds and writes site/live.json (+ site/live.js).

Runs in GitHub Actions every ~20 minutes. Uses only the Python standard
library, so nothing has to be installed. A source that fails is skipped and
noted in live.json "status"; the rest still update.

Sources (all free, no keys):
  - Google News RSS search, in English and Hebrew, per company
  - Yahoo Finance headline RSS, per ticker
  - Globes market RSS (Israel) and Yahoo Finance top stories (US), market-wide
  - SEC EDGAR filings (US-listed companies), only if the repository variable
    SEC_USER_AGENT is set (SEC asks automated clients to name themselves)
  - Prices: Yahoo Finance chart API, with Stooq as a fallback for US stocks
Only headlines, source names, times and links are kept, never article text.
"""
import datetime as dt
import email.utils
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
CONF = os.path.join(ROOT, "scripts", "sources.json")
CIK_CACHE = os.path.join(ROOT, "scripts", "sec_cik.json")
UA = "Mozilla/5.0 (compatible; RadarNewsBot/1.0; personal feed reader)"
NOW = dt.datetime.now(dt.timezone.utc)
STATUS = {}


def note(src, ok, n=0, err=None):
    s = STATUS.setdefault(src, {"ok": 0, "fail": 0, "items": 0})
    if ok:
        s["ok"] += 1
        s["items"] += n
    else:
        s["fail"] += 1
        if err:
            s["error"] = str(err)[:160]


def fetch(url, ua=UA, timeout=20, accept="*/*"):
    """Returns bytes, or raises. One retry on a temporary error."""
    last = None
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": accept,
                                                       "Accept-Language": "he,en;q=0.8"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
            code = getattr(e, "code", None)
            if code in (400, 401, 403, 404):
                break
            time.sleep(2 + attempt * 3)
    raise last


def polite():
    time.sleep(0.7)


# ---------- helpers ----------
TAG = re.compile(r"<[^>]+>")
HEB = re.compile(r"[\u0590-\u05FF]")


def clean_text(s):
    s = html.unescape(TAG.sub(" ", s or ""))
    return re.sub(r"\s+", " ", s).strip()


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)
    except (TypeError, ValueError):
        d = None
    if d is None:
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc)


def iso(d):
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def norm_title(t):
    return re.sub(r"[\W_]+", "", t.lower())[:90]


def item_id(url, title):
    return hashlib.sha1((norm_title(title) or url).encode("utf-8")).hexdigest()[:12]


def local(tag):
    return tag.rsplit("}", 1)[-1]


def parse_feed(raw):
    """RSS 2.0 or Atom -> list of dicts {title, url, at, source}."""
    root = ET.fromstring(raw)
    out = []
    for el in root.iter():
        name = local(el.tag)
        if name not in ("item", "entry"):
            continue
        d = {"title": "", "url": "", "at": None, "source": ""}
        for c in el:
            n = local(c.tag)
            if n == "title":
                d["title"] = clean_text(c.text)
            elif n == "link":
                href = c.get("href")
                if href and (c.get("rel") in (None, "alternate")):
                    d["url"] = href.strip()
                elif c.text and not d["url"]:
                    d["url"] = c.text.strip()
            elif n in ("pubDate", "published", "updated", "date") and not d["at"]:
                d["at"] = parse_date(c.text)
            elif n == "source":
                d["source"] = clean_text(c.text)
        if d["title"] and d["url"].startswith("http"):
            out.append(d)
    return out


# quote pages, option contracts and ticker lists are not news
JUNK = re.compile(r"stock price, news, quote|interactive stock chart|\b(call|put) \([A-Z]{1,5}\d{6}[CP]|"
                  r"tokenized stock|^([A-Z.]{1,6},){4,}|stock quote & history", re.I)


def alias_hit(title, aliases):
    if JUNK.search(title):
        return False
    low = title.lower()
    for a in aliases:
        if not a:
            continue
        if HEB.search(a):
            if a in title:
                return True
        elif len(a) <= 5 and a.isupper():
            if re.search(r"(?<![A-Za-z])" + re.escape(a) + r"(?![A-Za-z])", title):
                return True
        elif re.search(r"(?<![a-z])" + re.escape(a.lower()) + r"(?![a-z])", low):
            return True
    return False


SUFFIX = re.compile(r",?\s+(Inc\.?|Ltd\.?|Corporation|Corp\.?|Co\.?|Holdings?|SE|N\.V\.|plc|"
                    r"Industries|Technology|Technologies|Solutions|Resources|Group|The)\b\.?", re.I)


def short_en(name):
    n = re.sub(r"^The\s+", "", name or "")
    prev = None
    while prev != n:
        prev = n
        n = SUFFIX.sub("", n).strip(" ,.")
    return n or name


# ---------- inputs ----------
def load_radar():
    s = open(os.path.join(SITE, "data.js"), encoding="utf-8").read()
    s = s[s.index("=") + 1:].strip().rstrip(";")
    return json.loads(s)


def stock_conf(s, conf):
    c = dict(conf.get("stocks", {}).get(s["id"], {}))
    en = c.get("en") or [short_en(s.get("name_en", ""))]
    he = c.get("he") or ([s["name_he"]] if s.get("name_he") else [])
    if s["exchange"] != "TASE" and s["ticker"] not in en and not c.get("no_ticker"):
        en = en + [s["ticker"]]
    c["en"], c["he"] = en, he
    c.setdefault("gn_en", " OR ".join('"%s"' % a for a in en[:2]))
    c.setdefault("gn_he", " OR ".join('"%s"' % a for a in he[:2]) if he else "")
    c.setdefault("yahoo_rss", None if s["exchange"] == "TASE" else s["ticker"])
    c.setdefault("sec_ticker", None if s["exchange"] == "TASE" else s["ticker"])
    c.setdefault("quote", s["ticker"] + ".TA" if s["exchange"] == "TASE" else s["ticker"].replace(".", "-"))
    return c


# ---------- news sources ----------
def google_news(query, lang):
    if lang == "he":
        tail = "&hl=iw&gl=IL&ceid=IL:iw"
    else:
        tail = "&hl=en-US&gl=US&ceid=US:en"
    url = "https://news.google.com/rss/search?q=" + urllib.parse.quote(query + " when:3d") + tail
    items = parse_feed(fetch(url, accept="application/rss+xml"))
    for it in items:
        src = it["source"]
        if src and it["title"].endswith(" - " + src):
            it["title"] = it["title"][: -len(src) - 3].strip()
        elif " - " in it["title"] and not src:
            it["title"], it["source"] = it["title"].rsplit(" - ", 1)
    return items


def yahoo_rss(sym):
    url = ("https://feeds.finance.yahoo.com/rss/2.0/headline?s=" + urllib.parse.quote(sym)
           + "&region=US&lang=en-US")
    items = parse_feed(fetch(url, accept="application/rss+xml"))
    for it in items:
        it["source"] = it["source"] or "Yahoo Finance"
    return items


SEC_FORMS = {
    "8-K": "דיווח מיידי למשקיעים (8-K)", "10-Q": "דוח רבעוני (10-Q)", "10-K": "דוח שנתי (10-K)",
    "6-K": "דיווח של חברה זרה (6-K)", "20-F": "דוח שנתי של חברה זרה (20-F)",
    "4": "עסקה של בעל תפקיד במניות החברה (טופס 4)", "144": "הודעה על כוונה למכור מניות (טופס 144)",
    "SC 13G": "שינוי אצל בעל מניות גדול (13G)", "SC 13D": "שינוי אצל בעל מניות גדול (13D)",
    "SC 13G/A": "עדכון אצל בעל מניות גדול (13G)", "SC 13D/A": "עדכון אצל בעל מניות גדול (13D)",
    "DEF 14A": "זימון לאסיפת בעלי מניות (DEF 14A)", "S-3": "תשקיף מדף (S-3)", "424B5": "תשקיף להנפקה (424B5)",
}


def sec_ciks(ua):
    try:
        cache = json.load(open(CIK_CACHE, encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    if cache.get("_at", "")[:7] == NOW.strftime("%Y-%m") and len(cache) > 100:
        return cache
    raw = json.loads(fetch("https://www.sec.gov/files/company_tickers.json", ua=ua))
    cache = {v["ticker"].upper(): int(v["cik_str"]) for v in raw.values()}
    cache["_at"] = iso(NOW)
    json.dump(cache, open(CIK_CACHE, "w", encoding="utf-8"))
    return cache


def sec_filings(cik, ua, name):
    url = "https://data.sec.gov/submissions/CIK%010d.json" % cik
    j = json.loads(fetch(url, ua=ua))
    r = j.get("filings", {}).get("recent", {})
    out = []
    for i, form in enumerate(r.get("form", [])[:40]):
        if form not in SEC_FORMS:
            continue
        acc = r["accessionNumber"][i]
        doc = r["primaryDocument"][i]
        at = r.get("acceptanceDateTime", [None] * 40)[i] or r["filingDate"][i]
        d = parse_date(at)
        if not d:
            continue
        link = "https://www.sec.gov/Archives/edgar/data/%d/%s/%s" % (cik, acc.replace("-", ""), doc)
        out.append({"title": "%s: %s" % (name, SEC_FORMS[form]), "url": link, "at": d,
                    "source": "SEC EDGAR", "kind": "filing"})
    return out


# ---------- prices ----------
def yahoo_quote(sym):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(sym)
           + "?interval=1d&range=5d")
    j = json.loads(fetch(url, accept="application/json"))
    m = j["chart"]["result"][0]["meta"]
    p, pc = m.get("regularMarketPrice"), m.get("chartPreviousClose") or m.get("previousClose")
    if not p:
        raise ValueError("no price")
    curr = m.get("currency")
    if curr == "ILA":  # agorot -> shekels
        p, pc, curr = p / 100, (pc / 100 if pc else pc), "ILS"
    t = dt.datetime.fromtimestamp(m.get("regularMarketTime") or time.time(), dt.timezone.utc)
    return {"p": round(p, 4), "pc": round(pc, 4) if pc else None,
            "chg": round((p / pc - 1) * 100, 2) if pc else None, "t": iso(t), "cur": curr,
            "src": "Yahoo Finance", "url": "https://finance.yahoo.com/quote/" + urllib.parse.quote(sym)}


def stooq_quote(sym):
    url = "https://stooq.com/q/l/?s=%s.us&f=sd2t2ohlcvp&h&e=csv" % sym.lower()
    lines = fetch(url).decode("utf-8", "replace").strip().splitlines()
    head, row = lines[0].split(","), lines[1].split(",")
    d = dict(zip(head, row))
    p = float(d["Close"])
    pc = float(d["Prev"]) if d.get("Prev") not in (None, "", "N/D") else None
    t = parse_date(d["Date"] + "T" + d["Time"] + "Z") or NOW
    return {"p": p, "pc": pc, "chg": round((p / pc - 1) * 100, 2) if pc else None, "t": iso(t),
            "cur": "USD", "src": "Stooq", "url": "https://stooq.com/q/?s=%s.us" % sym.lower()}



# ---------- importance (0-6): decides what is pinned as "must know" ----------
MACRO = re.compile(r"\b(Fed|FOMC|Powell|rate (cut|hike|decision)s?|cuts? (interest )?rates|raises? (interest )?rates|"
                   r"interest rates?|CPI|inflation|jobs report|nonfarm|payrolls|recession|GDP|tariffs?|"
                   r"Treasury yields?|bond yields|sell-?off|selloff|plunge[sd]?|tumble[sd]?|sinks?|soars?|"
                   r"record high|all-time high|crash|bear market|correction)\b|"
                   r"ריבית|בנק ישראל|הפדרל|הפד\b|אינפלציה|מדד המחירים|מיתון|מכסים|תשואות האג\"ח|שיא כל הזמנים|"
                   r"שיא חדש|קריסה|צונח|צנח|נופל|מזנק|זינק|התרסקות", re.I)
INDEX = re.compile(r"S&P|Nasdaq|Dow|Wall Street|וול סטריט|נאסד\"ק|ת\"א[- ]?(35|125|90)|הבורסה בת\"א|מדד ת\"א", re.I)
EVENT = re.compile(r"\b(earnings|results|quarterly|guidance|beats?|misses|downgrade[sd]?|upgrade[sd]?|acquir\w*|"
                   r"merger|buyout|takeover|FDA|approval|lawsuit|sues?|probe|investigation|CEO|resign\w*|layoffs?|"
                   r"offering|IPO|contract)\b|דוחות|רבעון|תחזית|מיזוג|רכישת|רוכשת|הנפקה|תשקיף|מנכ\"ל|התפטר|"
                   r"פיטורים|חוזה|הזמנה גדולה|תביעה|חקירה|שדרוג|הורדת המלצה", re.I)
MINOR = re.compile(r"\b(dividend|buyback|price target|revenue|profit|order|deal)\b|דיבידנד|מחיר יעד|הכנסות|רווח|עסקה", re.I)
OPINION = re.compile(r"\?|\b(I'd|I’d|my |should you|is it|buy now|only one|best stock|top \d+|\d+ stocks?|"
                     r"narrative|undervalued|overvalued|bull case|bear case)\b", re.I)
PREMIER = ("reuters", "bloomberg", "wall street journal", "wsj", "cnbc", "financial times", "ft.com", "associated press",
           "ap news", "barron", "marketwatch", "גלובס", "כלכליסט", "דה מרקר", "themarker", "ice", "ביזפורטל")
TOKEN = re.compile(r"[a-z0-9\u0590-\u05ff]{3,}")
STOP = set("the and for with from that this into its are was has have will after over amid says stock stocks shares "
           "של על עם את זה כי גם אחרי לא הוא היא מניית מניות".split())


def toks(t):
    return {w for w in TOKEN.findall(t.lower()) if w not in STOP}


def score_items(items, names=()):
    # company names are left out when matching stories, or every story about a company looks the same
    drop = set()
    for n in names:
        drop |= toks(n)
    tk = [toks(x["t"]) - drop for x in items]
    for i, x in enumerate(items):
        t = x["t"]
        src = x["src"].lower()
        macro = bool(MACRO.search(t)) and (bool(INDEX.search(t)) or not x["sids"]) and x["kind"] != "filing"
        ev = bool(x["sids"]) and x["kind"] != "filing" and bool(EVENT.search(t))
        imp = 0
        if macro:
            imp += 3 if (INDEX.search(t) or re.search(r"Fed|FOMC|ריבית|בנק ישראל|הפד|אינפלציה|CPI", t, re.I)) else 2
        if ev:
            imp += 2
        elif x["sids"] and x["kind"] != "filing" and MINOR.search(t):
            imp += 1
        if OPINION.search(t):
            imp -= 1
        if x["kind"] == "filing":
            imp += 2 if "8-K" in t or "6-K" in t else 1
        if any(p in src for p in PREMIER):
            imp += 1
        # how many different sources ran the same story in the last day
        srcs = {x["src"]}
        if len(tk[i]) >= 3:
            for j, y in enumerate(items):
                if j == i or y["src"] in srcs:
                    continue
                inter = len(tk[i] & tk[j])
                if inter >= 3 and inter / max(1, min(len(tk[i]), len(tk[j]))) >= 0.6:
                    srcs.add(y["src"])
        cov = len(srcs)
        imp += min(cov - 1, 2)
        x["imp"] = max(0, min(imp, 6))
        x["cov"] = cov

# ---------- main ----------
def main():
    conf = json.load(open(CONF, encoding="utf-8"))
    radar = load_radar()
    stocks = radar["stocks"]
    live_path = os.path.join(SITE, "live.json")
    try:
        old = json.load(open(live_path, encoding="utf-8"))
    except (OSError, ValueError):
        old = {"items": [], "quotes": {}}
    found = []  # (raw item, stock id or None, market, kind)

    for s in stocks:
        c = stock_conf(s, conf)
        aliases = c["en"] + c["he"]
        mk = "il" if s["exchange"] == "TASE" else "us"
        jobs = [("Google News", lambda c=c: google_news(c["gn_en"], "en"))]
        if c["gn_he"]:
            jobs.append(("Google News עברית", lambda c=c: google_news(c["gn_he"], "he")))
        if c["yahoo_rss"]:
            jobs.append(("Yahoo Finance", lambda c=c: yahoo_rss(c["yahoo_rss"])))
        for src, job in jobs:
            try:
                got = [it for it in job() if alias_hit(it["title"], aliases)]
                note(src, True, len(got))
                found += [(it, s["id"], mk, "news") for it in got]
            except Exception as e:  # noqa: BLE001
                note(src, False, err="%s: %s" % (s["ticker"], e))
            polite()

    for f in conf.get("market_feeds", []):
        try:
            got = parse_feed(fetch(f["url"], accept="application/rss+xml"))
            note(f["name"], True, len(got))
            for it in got:
                src = it["source"]
                if src and it["title"].endswith(" - " + src):
                    it["title"] = it["title"][: -len(src) - 3].strip()
                it["source"] = src or f["name"]
                sid = None
                for s in stocks:  # tag a market headline with a stock it names
                    c = stock_conf(s, conf)
                    if alias_hit(it["title"], c["en"] + c["he"]):
                        sid = s["id"]
                        break
                found.append((it, sid, f.get("market"), "market"))
        except Exception as e:  # noqa: BLE001
            note(f["name"], False, err=e)
        polite()

    ua = os.environ.get("SEC_USER_AGENT", "").strip()
    if ua:
        try:
            ciks = sec_ciks(ua)
            for s in stocks:
                c = stock_conf(s, conf)
                t = (c.get("sec_ticker") or "").upper()
                if not t or t not in ciks:
                    continue
                try:
                    got = sec_filings(ciks[t], ua, s.get("name_en") or t)
                    note("SEC EDGAR", True, len(got))
                    found += [(it, s["id"], "il" if s["exchange"] == "TASE" else "us", "filing") for it in got]
                except Exception as e:  # noqa: BLE001
                    note("SEC EDGAR", False, err=e)
                time.sleep(0.3)
        except Exception as e:  # noqa: BLE001
            note("SEC EDGAR", False, err=e)
    else:
        STATUS["SEC EDGAR"] = {"ok": 0, "fail": 0, "items": 0, "off": True}

    # ---- merge with what we already had ----
    cutoff = NOW - dt.timedelta(days=conf.get("keep_days", 10))
    items = {x["id"]: x for x in old.get("items", [])}
    by_title = {norm_title(x["t"]): x["id"] for x in items.values()}
    for it, sid, mk, kind in found:
        at = it["at"] or NOW
        if at > NOW + dt.timedelta(hours=1):
            at = NOW
        if at < cutoff:
            continue
        key = item_id(it["url"], it["title"])
        key = by_title.get(norm_title(it["title"]), key)
        x = items.get(key)
        if x is None:
            x = {"id": key, "t": it["title"][:300], "lang": "he" if HEB.search(it["title"]) else "en",
                 "src": (it.get("source") or urllib.parse.urlparse(it["url"]).hostname or "")[:60],
                 "url": it["url"], "at": iso(at), "seen": iso(NOW), "sids": [], "mk": mk,
                 "kind": it.get("kind") or kind}
            items[key] = x
            by_title[norm_title(x["t"])] = key
        if sid and sid not in x["sids"]:
            x["sids"].append(sid)
        if mk and not x.get("mk"):
            x["mk"] = mk
    keep = [x for x in items.values() if parse_date(x["at"]) and parse_date(x["at"]) >= cutoff
            and not JUNK.search(x["t"])]
    keep.sort(key=lambda x: x["at"], reverse=True)
    keep = keep[: conf.get("max_items", 600)]
    names = []
    for s in stocks:
        c = stock_conf(s, conf)
        names += c["en"] + c["he"] + [s.get("name_en", ""), s.get("name_he", ""), s["ticker"]]
    score_items(keep, names)

    # ---- prices ----
    quotes = dict(old.get("quotes", {}))
    targets = [(s["id"], stock_conf(s, conf)["quote"], s["exchange"] != "TASE") for s in stocks]
    targets += [("mk-" + k, v, False) for k, v in conf.get("indices", {}).items()]
    for qid, sym, us in targets:
        q = None
        try:
            q = yahoo_quote(sym)
            note("מחירים: Yahoo", True, 1)
        except Exception as e:  # noqa: BLE001
            note("מחירים: Yahoo", False, err=e)
            if us:
                try:
                    q = stooq_quote(sym)
                    note("מחירים: Stooq", True, 1)
                except Exception as e2:  # noqa: BLE001
                    note("מחירים: Stooq", False, err=e2)
        if q:
            quotes[qid] = q
        time.sleep(0.4)

    out = {"generated": iso(NOW), "items": keep, "quotes": quotes, "status": STATUS}
    body = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    open(live_path, "w", encoding="utf-8").write(body)
    open(os.path.join(SITE, "live.js"), "w", encoding="utf-8").write("window.RADAR_LIVE=" + body + ";\n")
    new = len([x for x in keep if x["seen"] == iso(NOW)])
    print("live.json: %d items (%d new), %d quotes" % (len(keep), new, len(quotes)))
    for k, v in STATUS.items():
        print("  %-22s %s" % (k, v))
    print("must-know candidates (imp>=4, last 36h):")
    for x in [x for x in keep if x.get("imp", 0) >= 4 and parse_date(x["at"]) > NOW - dt.timedelta(hours=36)][:12]:
        print("     imp %d cov %d | %s | %s" % (x["imp"], x["cov"], x["src"][:18], x["t"][:90]))
    print("newest headlines per stock:")
    for s in stocks:
        mine = [x for x in keep if s["id"] in x["sids"]]
        print("  %s: %d" % (s["ticker"], len(mine)))
        for x in mine[:4]:
            print("     %s | %s | %s" % (x["at"][5:16], x["src"][:20], x["t"][:90]))
    gen = [x for x in keep if not x["sids"]]
    print("  market-wide: %d" % len(gen))
    for x in gen[:4]:
        print("     %s | %s | %s" % (x["at"][5:16], x["src"][:20], x["t"][:90]))
    if not any(v.get("ok") for v in STATUS.values()):
        print("every source failed", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
