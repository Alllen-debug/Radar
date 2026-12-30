#!/usr/bin/env python3
"""Market data for the Stocks tab. Runs after fetch_news.py in GitHub Actions.

Writes:
  site/x.json, site/x.js   one summary per security with full data: price, day change,
                           returns for every chart range, size, volatility, dividend, profile
  site/h/<SYM>.json        chart data per security: today (5 min), 5 days (15 min),
                           2 years daily, monthly back to 10+ years
  site/universe.json       search list: every US-listed stock and ETF, plus the TASE names we know

Daily parts (2y daily, monthly, profile) are fetched once per UTC day; the rest every run.
The previous published files are read from PAGES_BASE so a run does not start from zero.
Standard library only. Sources: Yahoo Finance (charts, profile), Nasdaq Trader (symbol list).
"""
import datetime as dt
import http.cookiejar
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
HDIR = os.path.join(SITE, "h")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
NOW = dt.datetime.now(dt.timezone.utc)
TODAY = NOW.strftime("%Y-%m-%d")
BASE = os.environ.get("PAGES_BASE", "").rstrip("/")
STATUS = {}
JAR = http.cookiejar.CookieJar()
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(JAR))

SECTOR_HE = {"Technology": "טכנולוגיה", "Financial Services": "פיננסים", "Healthcare": "בריאות",
             "Consumer Cyclical": "צריכה", "Consumer Defensive": "צריכה בסיסית", "Communication Services": "תקשורת ומדיה",
             "Industrials": "תעשייה", "Energy": "אנרגיה", "Utilities": "תשתיות חשמל ומים", "Real Estate": "נדל\"ן",
             "Basic Materials": "חומרי גלם"}


def note(k, ok, err=None):
    s = STATUS.setdefault(k, {"ok": 0, "fail": 0})
    s["ok" if ok else "fail"] += 1
    if err and not ok:
        s["error"] = str(err)[:160]


def get(url, timeout=25, accept="*/*", headers=None, opener=None):
    last = None
    for attempt in range(2):
        try:
            h = {"User-Agent": UA, "Accept": accept}
            h.update(headers or {})
            req = urllib.request.Request(url, headers=h)
            with (opener or OPENER).open(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
            if getattr(e, "code", None) in (400, 401, 403, 404):
                break
            time.sleep(2 + 3 * attempt)
    raise last


def fname(sym):
    return re.sub(r"[^A-Za-z0-9.-]", "_", sym) + ".json"


def published(path):
    if not BASE:
        return None
    try:
        return json.loads(get(BASE + "/" + path + "?t=%d" % time.time(), timeout=15))
    except Exception:  # noqa: BLE001
        return None


# ---------- Yahoo ----------
def chart(sym, rng, interval):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=%s&interval=%s&includePrePost=false"
           % (urllib.parse.quote(sym), rng, interval))
    j = json.loads(get(url, accept="application/json"))
    r = j["chart"]["result"][0]
    meta = r["meta"]
    ts = r.get("timestamp") or []
    q = (r.get("indicators", {}).get("quote") or [{}])[0]
    cl = q.get("close") or []
    div = 100.0 if meta.get("currency") == "ILA" else 1.0
    pts = [(t, round(c / div, 4)) for t, c in zip(ts, cl) if c is not None]
    return meta, fix_scale(pts)


def fix_scale(pts):
    """Some TASE histories switch between agorot and shekels; put the older part on the newer scale."""
    out = list(pts)
    for i in range(len(out) - 1, 0, -1):
        a, b = out[i - 1][1], out[i][1]
        if a and b and (a / b > 30 or b / a > 30):
            f = 0.01 if a / b > 30 else 100.0
            out[:i] = [(t, round(v * f, 4)) for t, v in out[:i]]
    return out


CRUMB = {"v": None, "tried": False}


def crumb():
    if CRUMB["tried"]:
        return CRUMB["v"]
    CRUMB["tried"] = True
    try:
        try:
            get("https://fc.yahoo.com/", timeout=15)
        except Exception:  # noqa: BLE001  (404 is normal; it still sets the cookie)
            pass
        c = get("https://query1.finance.yahoo.com/v1/test/getcrumb", timeout=15).decode().strip()
        if c and len(c) < 40 and "<" not in c:
            CRUMB["v"] = c
    except Exception as e:  # noqa: BLE001
        note("פרופיל: Yahoo", False, e)
    return CRUMB["v"]


def profile(sym):
    c = crumb()
    if not c:
        return {}
    mods = "assetProfile,summaryDetail,defaultKeyStatistics,price,financialData"
    url = ("https://query1.finance.yahoo.com/v10/finance/quoteSummary/%s?modules=%s&crumb=%s"
           % (urllib.parse.quote(sym), mods, urllib.parse.quote(c)))
    j = json.loads(get(url, accept="application/json"))
    res = (j.get("quoteSummary", {}).get("result") or [{}])[0]
    ap, sd, ks, pr, fd = (res.get(k, {}) for k in ("assetProfile", "summaryDetail", "defaultKeyStatistics", "price", "financialData"))
    raw = lambda d, k: (d.get(k) or {}).get("raw") if isinstance(d.get(k), dict) else d.get(k)
    out = {
        "sector": ap.get("sector"), "industry": ap.get("industry"), "web": ap.get("website"),
        "summary": (ap.get("longBusinessSummary") or "")[:900], "country": ap.get("country"),
        "mcap": raw(pr, "marketCap") or raw(sd, "marketCap") or raw(sd, "totalAssets"),
        "pe": raw(sd, "trailingPE"), "fpe": raw(sd, "forwardPE") or raw(ks, "forwardPE"),
        "dy": raw(sd, "dividendYield") or raw(sd, "yield") or raw(sd, "trailingAnnualDividendYield"),
        "beta": raw(sd, "beta") or raw(ks, "beta3Year"), "rg": raw(fd, "revenueGrowth"),
        "er": raw(ks, "annualReportExpenseRatio") or raw(sd, "expenseRatio"),
        "long": pr.get("longName") or pr.get("shortName"),
    }
    return {k: v for k, v in out.items() if v not in (None, "", {})}


# ---------- maths ----------
def ret(series, days_back=None, months_back=None, last=None):
    """% change from the close on/before (last date - period) to the last value."""
    if not series:
        return None
    lt, lv = last or series[-1]
    end = dt.datetime.fromtimestamp(lt, dt.timezone.utc)
    if days_back is not None:
        start = end - dt.timedelta(days=days_back)
    else:
        y, m = end.year, end.month - months_back
        while m <= 0:
            m += 12
            y -= 1
        start = end.replace(year=y, month=m, day=min(end.day, 28))
    st = start.timestamp()
    base = None
    for t, v in series:
        if t <= st:
            base = v
        else:
            break
    if base is None or series[0][0] > st + 86400 * 20:
        return None
    return round((lv / base - 1) * 100, 2) if base else None


def vol(daily):
    xs = [v for _, v in daily[-253:]]
    rs = [math.log(b / a) for a, b in zip(xs, xs[1:]) if a and b]
    if len(rs) < 60:
        return None
    m = sum(rs) / len(rs)
    sd = math.sqrt(sum((r - m) ** 2 for r in rs) / (len(rs) - 1))
    return round(sd * math.sqrt(252) * 100, 1)


# ---------- universe (search list) ----------
NOISE = re.compile(r"\b(warrants?|rights?|units?|preferred|notes? due|debentures?|subordinated|%|depositary shares? each representing a fraction)\b", re.I)
TRIM = re.compile(r"\s*[-–]?\s*(Class [A-Z] )?(Common Stock|Ordinary Shares|Common Shares|American Depositary Shares|ADS|Shares of Beneficial Interest)\b.*$", re.I)


def build_universe(deep):
    rows = {}
    try:
        txt = get("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", timeout=40).decode("latin-1")
        for line in txt.splitlines()[1:]:
            f = line.split("|")
            if len(f) < 8 or f[3] != "N" or NOISE.search(f[1]):
                continue
            sym = f[0].replace(".", "-")
            rows[sym] = [sym, TRIM.sub("", f[1]).strip()[:70], "NASDAQ", "etf" if f[6] == "Y" else "stock"]
        note("רשימת מניות: Nasdaq", True)
    except Exception as e:  # noqa: BLE001
        note("רשימת מניות: Nasdaq", False, e)
    try:
        txt = get("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", timeout=40).decode("latin-1")
        exn = {"N": "NYSE", "A": "NYSE American", "P": "NYSE Arca", "Z": "Cboe", "V": "IEX"}
        for line in txt.splitlines()[1:]:
            f = line.split("|")
            if len(f) < 8 or f[6] != "N" or NOISE.search(f[1]):
                continue
            sym = f[0].replace(".", "-")
            if "$" in sym:
                continue
            rows[sym] = [sym, TRIM.sub("", f[1]).strip()[:70], exn.get(f[2], f[2]), "etf" if f[4] == "Y" else "stock"]
        note("רשימת מניות: NYSE ואחרות", True)
    except Exception as e:  # noqa: BLE001
        note("רשימת מניות: NYSE ואחרות", False, e)
    for d in deep:
        rows[d["sym"]] = [d["sym"], d["en"], d["ex"], d["type"], d.get("he", "")]
    return sorted(rows.values(), key=lambda r: r[0])


# ---------- main ----------
def main():
    seed = json.load(open(os.path.join(ROOT, "scripts", "universe_seed.json"), encoding="utf-8"))["items"]
    s = open(os.path.join(SITE, "data.js"), encoding="utf-8").read()
    radar = json.loads(s[s.index("=") + 1:].strip().rstrip(";"))
    deep = []
    for st in radar["stocks"]:
        sym = st["ticker"] + ".TA" if st["exchange"] == "TASE" else st["ticker"].replace(".", "-")
        deep.append({"sym": sym, "id": st["id"], "type": "stock", "ex": st["exchange"], "en": st.get("name_en", ""),
                     "he": st.get("name_he", ""), "sec": st.get("sector_he", ""), "radar": True})
    have = {d["sym"] for d in deep}
    for it in seed:
        if it["sym"] not in have:
            d = dict(it)
            d["id"] = "x-" + it["sym"]
            deep.append(d)
            have.add(it["sym"])
    bench = [{"sym": "^GSPC", "id": "b-sp500", "type": "index", "ex": "INDEX", "en": "S&P 500", "he": "S&P 500"},
             {"sym": "^TA125.TA", "id": "b-ta125", "type": "index", "ex": "INDEX", "en": "TA-125", "he": "ת\"א 125"}]

    prev = published("x.json") or {}
    prev_items = {x["sym"]: x for x in prev.get("items", [])}
    os.makedirs(HDIR, exist_ok=True)
    out = []
    dropped = []
    for d in deep + bench:
        sym = d["sym"]
        old = published("h/" + fname(sym)) if BASE else None
        px = prev_items.get(sym, {})
        h = {"sym": sym, "v": 2}
        try:
            meta, pts = chart(sym, "5d", "15m")
            note("גרפים: Yahoo", True)
        except Exception as e:  # noqa: BLE001
            note("גרפים: Yahoo", False, e)
            if old:  # keep the last good data
                json.dump(old, open(os.path.join(HDIR, fname(sym)), "w"), separators=(",", ":"))
                if px:
                    out.append(px)
            elif getattr(e, "code", None) == 404:
                dropped.append(sym)
            time.sleep(0.4)
            continue
        cur = meta.get("currency")
        cur = "ILS" if cur == "ILA" else cur
        price = meta.get("regularMarketPrice")
        if price and meta.get("currency") == "ILA":
            price = price / 100
        days = sorted({dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%d") for t, _ in pts})
        last_day = days[-1] if days else None
        intraday = [p for p in pts if dt.datetime.fromtimestamp(p[0], dt.timezone.utc).strftime("%Y-%m-%d") == last_day]
        before = [p for p in pts if last_day and dt.datetime.fromtimestamp(p[0], dt.timezone.utc).strftime("%Y-%m-%d") < last_day]
        h["i"] = intraday
        h["w"] = pts[::2] if len(pts) > 200 else pts
        fresh_daily = old and old.get("v") == 2 and old.get("daily_at") == TODAY and old.get("d")
        if fresh_daily:
            h["d"], h["m"], h["daily_at"] = old["d"], old.get("m", []), old["daily_at"]
            prof = px.get("prof", {})
        else:
            try:
                _, daily = chart(sym, "2y", "1d")
                _, monthly = chart(sym, "max", "1mo")
                h["d"] = daily
                h["m"] = monthly[-150:]
                h["daily_at"] = TODAY
                note("היסטוריה: Yahoo", True)
            except Exception as e:  # noqa: BLE001
                note("היסטוריה: Yahoo", False, e)
                h["d"], h["m"] = (old or {}).get("d", []), (old or {}).get("m", [])
                h["daily_at"] = (old or {}).get("daily_at")
            prof = px.get("prof", {})
            if d["type"] != "index":
                try:
                    p2 = profile(sym)
                    if p2:
                        prof = p2
                        note("פרופיל: Yahoo", True)
                except Exception as e:  # noqa: BLE001
                    note("פרופיל: Yahoo", False, e)
            time.sleep(0.4)
        json.dump(h, open(os.path.join(HDIR, fname(sym)), "w"), separators=(",", ":"))
        daily = h.get("d") or []
        prev_close = before[-1][1] if before else (meta.get("chartPreviousClose") if not daily else None)
        if prev_close is None and daily:
            prev_close = daily[-2][1] if len(daily) > 1 else None
        last = (meta.get("regularMarketTime") or (pts[-1][0] if pts else time.time()), price or (pts[-1][1] if pts else None))
        dser = daily + ([last] if daily and last[0] > daily[-1][0] else [])
        mser = (h.get("m") or []) + ([last] if h.get("m") and last[0] > h["m"][-1][0] else [])
        r = {"d1": round((last[1] / prev_close - 1) * 100, 2) if prev_close and last[1] else None,
             "w1": round((last[1] / h["w"][0][1] - 1) * 100, 2) if h["w"] and last[1] else None,
             "m1": ret(dser, days_back=30), "m3": ret(dser, days_back=91), "m6": ret(dser, days_back=182),
             "y1": ret(dser, days_back=365), "y5": ret(mser, months_back=60), "y10": ret(mser, months_back=120)}
        first = (h.get("m") or daily or [[None]])[0][0]
        item = {"sym": sym, "id": d["id"], "type": d["type"], "ex": d["ex"], "en": d.get("en"), "he": d.get("he"),
                "sec": d.get("sec"), "desc": d.get("desc"), "cur": cur, "p": round(last[1], 4) if last[1] else None,
                "pc": prev_close, "t": dt.datetime.fromtimestamp(last[0], dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "r": r, "vol": vol(daily), "since": dt.datetime.fromtimestamp(first, dt.timezone.utc).strftime("%Y-%m-%d") if first else None,
                "spark": [v for _, v in daily[-60:]][::2], "prof": prof, "radar": bool(d.get("radar"))}
        out.append(item)
        time.sleep(0.4)

    # can the browser read Yahoo directly? (for securities outside the list)
    cors = None
    try:
        req = urllib.request.Request("https://query1.finance.yahoo.com/v8/finance/chart/AAPL?range=1d&interval=1d",
                                     headers={"User-Agent": UA, "Origin": "https://example.github.io"})
        with OPENER.open(req, timeout=15) as resp:
            cors = resp.headers.get("Access-Control-Allow-Origin")
    except Exception as e:  # noqa: BLE001
        cors = "error: %s" % str(e)[:60]

    uni = published("universe.json")
    if not uni or uni.get("at", "")[:10] < (NOW - dt.timedelta(days=6)).strftime("%Y-%m-%d") or len(uni.get("rows", [])) < 1000:
        rows = build_universe(deep)
        if len(rows) > 1000 or not uni:
            uni = {"at": TODAY, "rows": rows}
    else:
        have = {r[0] for r in uni["rows"]}
        for d in deep:
            if d["sym"] not in have:
                uni["rows"].append([d["sym"], d["en"], d["ex"], d["type"], d.get("he", "")])
    json.dump(uni, open(os.path.join(SITE, "universe.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    res = {"generated": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), "items": out, "dropped": dropped, "cors_yahoo": cors,
           "status": STATUS, "universe_n": len(uni.get("rows", []))}
    body = json.dumps(res, ensure_ascii=False, separators=(",", ":"))
    open(os.path.join(SITE, "x.json"), "w", encoding="utf-8").write(body)
    open(os.path.join(SITE, "x.js"), "w", encoding="utf-8").write("window.RADAR_X=" + body + ";\n")
    print("x.json: %d securities, universe %d, dropped %s, browser CORS from Yahoo: %s" % (len(out), len(uni.get("rows", [])), dropped, cors))
    for k, v in STATUS.items():
        print("  %-26s %s" % (k, v))
    for x in out[:3] + [x for x in out if x["ex"] == "TASE"][:2]:
        print("  sample %s %s %s %s r=%s vol=%s since=%s prof=%s" % (x["sym"], x["p"], x["cur"], x["t"], x["r"], x["vol"], x["since"], sorted(x["prof"])[:6]))
    if not out:
        sys.exit(1)


if __name__ == "__main__":
    main()
