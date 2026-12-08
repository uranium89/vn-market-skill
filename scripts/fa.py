#!/usr/bin/env python3
"""fa - one CLI for Vietnam market data on the FireAnt public API.

Stdlib only. Auth is an anonymous login token, cached on disk.

    fa auth
    fa search vietcombank
    fa price VCB --from 2025-01-01 --to 2025-12-31
    fa get /symbols/VCB --raw

Every command prints a JSON envelope:
    source / endpoints / fetched_at / units / count / data
so a claim can always be traced back to the call that produced it.
"""

import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = "https://api.fireant.vn"
CACHE_DIR = os.environ.get("VN_MARKET_CACHE") or os.path.expanduser("~/.cache/vn-market")
TOKEN_FILE = os.path.join(CACHE_DIR, "token.json")
TZ = dt.timezone(dt.timedelta(hours=7))  # Asia/Ho_Chi_Minh
UA = "vn-market-skill/1.0 (+https://github.com/uranium89/vn-market-skill)"


class ApiError(RuntimeError):
    def __init__(self, status, path, body):
        self.status = status
        self.path = path
        self.body = body
        super().__init__("HTTP %s on %s: %s" % (status, path, body[:300]))


# ---------------------------------------------------------------- plumbing


def now_local():
    return dt.datetime.now(TZ).replace(microsecond=0)


def iso_day(value):
    """Accept 2025-01-31, 2025-01-31T00:00:00, today, -30d, -6m, -2y."""
    if value in (None, ""):
        return None
    value = str(value).strip()
    if value in ("today", "now"):
        return now_local().date().isoformat()
    if value[0] in "-+" and value[-1] in "dwmy" and value[1:-1].isdigit():
        n = int(value[1:-1]) * (-1 if value[0] == "-" else 1)
        days = {"d": 1, "w": 7, "m": 30, "y": 365}[value[-1]] * n
        return (now_local().date() + dt.timedelta(days=days)).isoformat()
    return value[:10]


def load_token():
    try:
        with open(TOKEN_FILE) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def token_is_fresh(record):
    if not record or not record.get("accessToken"):
        return False
    return record.get("expiresAt", 0) - time.time() > 300


def jwt_expiry(token):
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        import base64

        claims = json.loads(base64.urlsafe_b64decode(payload))
        return float(claims.get("exp", 0))
    except Exception:
        return time.time() + 3600


def login():
    body = json.dumps({}).encode()
    req = urllib.request.Request(
        BASE + "/authentication/anonymous-login",
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": UA},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if not payload.get("succeeded", True) or not payload.get("accessToken"):
        raise RuntimeError("anonymous login failed: %s" % payload)
    record = {
        "accessToken": payload["accessToken"],
        "expiresAt": jwt_expiry(payload["accessToken"]),
        "fetchedAt": now_local().isoformat(),
    }
    os.makedirs(CACHE_DIR, exist_ok=True)
    tmp = TOKEN_FILE + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(record, fh)
    os.chmod(tmp, 0o600)
    os.replace(tmp, TOKEN_FILE)
    return record


def token(force=False):
    record = None if force else load_token()
    if token_is_fresh(record):
        return record["accessToken"]
    return login()["accessToken"]


def cache_path(path, params):
    key = path + "?" + urllib.parse.urlencode(sorted(params.items()))
    import hashlib

    name = hashlib.sha1(key.encode()).hexdigest()[:16]
    return os.path.join(CACHE_DIR, "http", name + ".json")


def read_cache(path, params, max_age):
    if max_age <= 0:
        return None
    try:
        with open(cache_path(path, params)) as fh:
            blob = json.load(fh)
        if time.time() - blob["at"] <= max_age:
            return blob["data"]
    except (OSError, ValueError, KeyError):
        return None
    return None


def write_cache(path, params, data):
    try:
        os.makedirs(os.path.join(CACHE_DIR, "http"), exist_ok=True)
        target = cache_path(path, params)
        with open(target + ".tmp", "w") as fh:
            json.dump({"at": time.time(), "data": data}, fh)
        os.replace(target + ".tmp", target)
    except OSError:
        pass


def api_get(path, params=None, max_age=0, retries=4):
    params = {k: v for k, v in (params or {}).items() if v is not None}
    cached = read_cache(path, params, max_age)
    if cached is not None:
        return cached
    url = BASE + path + (("?" + urllib.parse.urlencode(params)) if params else "")
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": "Bearer " + token(),
                "Accept": "application/json",
                "User-Agent": UA,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.load(resp)
            write_cache(path, params, data)
            return data
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf8", "replace")
            if exc.code == 401 and attempt == 0:
                token(force=True)
                continue
            edge_404 = exc.code == 404 and body.lstrip().startswith("<")
            if (exc.code in (429, 500, 502, 503, 504) or edge_404) and attempt < retries - 1:
                # A 404 with an HTML body comes from an edge proxy, not from the
                # API. The API answers a genuinely missing path with JSON or text.
                # The proxy recovers on its own within a few seconds.
                delay = (2.0 * (attempt + 1) ** 1.5) if edge_404 else (1.5 * (attempt + 1))
                sys.stderr.write("retry %d/%d in %.0fs: %s\n" % (attempt + 1, retries, delay, path))
                last = ApiError(exc.code, path, body)
                time.sleep(delay)
                continue
            raise ApiError(exc.code, path, body)
        except urllib.error.URLError as exc:
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise ApiError(0, path, str(last))


def add_change(rows, close_key="priceClose", base_key="priceBasic"):
    """Percent move against the reference price, so no reader has to trust a hand computation."""
    for row in rows if isinstance(rows, list) else []:
        close, base = row.get(close_key), row.get(base_key)
        if close is None or not base:
            continue
        row["changePercent"] = round((close / base - 1) * 100, 2)
    return rows


def emit(data, endpoints, args, units=None, extra=None):
    """Print the provenance envelope. --select trims rows to the fields asked for."""
    if args.select and isinstance(data, list):
        keep = [f.strip() for f in args.select.split(",") if f.strip()]
        data = [{k: row.get(k) for k in keep if k in row} for row in data]
    envelope = {
        "source": "fireant",
        "endpoints": endpoints if isinstance(endpoints, list) else [endpoints],
        "fetched_at": now_local().isoformat(),
    }
    if units:
        envelope["units"] = units
    if isinstance(data, list):
        envelope["count"] = len(data)
    if extra:
        envelope.update(extra)
    envelope["data"] = data
    json.dump(envelope, sys.stdout, ensure_ascii=False, indent=2 if args.pretty else None)
    sys.stdout.write("\n")


# --------------------------------------------------------------- commands

PRICE_UNITS = {
    "price": "price x row['unit'] = VND. Stocks use unit 1000 so 49.65 means 49,650 VND; indices use unit 1.0 and print in points",
    "totalValue": "VND",
    "foreignValue": "VND",
    "volume": "shares",
}
FIN_UNITS = {"amounts": "VND unless a field name says otherwise", "ratios": "percent or multiple as named"}
NO_UNITS = None


def cmd_auth(args):
    record = load_token()
    ok = token_is_fresh(record)
    emit(
        {
            "authenticated": bool(ok),
            "expires_at": dt.datetime.fromtimestamp(record["expiresAt"], TZ).isoformat() if record else None,
            "token_file": TOKEN_FILE,
        },
        "/authentication/anonymous-login",
        args,
    )


def cmd_get(args):
    params = {}
    for pair in args.query or []:
        if "=" not in pair:
            raise SystemExit("--query expects key=value, got %r" % pair)
        k, v = pair.split("=", 1)
        params[k] = v
    data = api_get(args.path, params, max_age=args.max_age)
    emit(data, args.path, args, extra={"params": params} if params else None)


def cmd_search(args):
    data = api_get("/symbols/search", {"keywords": args.keywords})
    emit(data, "/symbols/search", args)


def cmd_symbol(args):
    data = api_get("/symbols/" + args.symbol.upper())
    emit(data, "/symbols/%s" % args.symbol.upper(), args)


def cmd_price(args):
    sym = args.symbol.upper()
    params = {
        "startDate": iso_day(args.start),
        "endDate": iso_day(args.end),
        "limit": args.limit,
        "offset": args.offset,
    }
    if not params["startDate"] or not params["endDate"]:
        raise SystemExit("price needs --from and --to (YYYY-MM-DD)")
    data = api_get("/symbols/%s/historical-quotes" % sym, params, max_age=args.max_age)
    if args.vnd:
        for row in data if isinstance(data, list) else []:
            mult = row.get("unit")
            if not mult:
                continue
            for field in ("priceOpen", "priceHigh", "priceLow", "priceClose", "priceBasic", "priceAverage"):
                if row.get(field) is not None:
                    row[field] = round(row[field] * mult, 2)
    if args.change:
        add_change(data)
    units = PRICE_UNITS if not args.vnd else {"price": "VND (already multiplied)", "totalValue": "VND"}
    emit(data, "/symbols/%s/historical-quotes" % sym, args, units=units)


def cmd_financials(args):
    sym = args.symbol.upper()
    if args.period not in ("Y", "Q"):
        raise SystemExit("--period is Y or Q")
    data = api_get(
        "/symbols/%s/financial-data" % sym,
        {"type": args.period, "count": args.count},
        max_age=args.max_age,
    )
    if args.fields:
        wanted = [f.strip().lower() for f in args.fields.split(",") if f.strip()]
        picked = []
        for period in data or []:
            values = period.get("financialValues") or {}
            chosen = {}
            for key, value in values.items():
                if key.lower() in wanted:
                    chosen[key] = value
            picked.append(
                {
                    "symbol": period.get("symbol"),
                    "year": period.get("year"),
                    "quarter": period.get("quarter"),
                    "values": chosen,
                }
            )
            for name in wanted:
                if not any(k.lower() == name for k in chosen):
                    picked[-1]["values"]["_missing:" + name] = None
        data = picked
    emit(
        data,
        "/symbols/%s/financial-data?type=%s&count=%s" % (sym, args.period, args.count),
        args,
        units=FIN_UNITS,
    )


def cmd_statement(args):
    """Raw line items from the balance sheet or income statement."""
    sym = args.symbol.upper()
    params = {"type": args.statement, "period": args.period, "limit": args.count}
    data = api_get("/symbols/%s/financial-reports" % sym, params, max_age=args.max_age)
    emit(data, "/symbols/%s/financial-reports" % sym, args, units=FIN_UNITS, extra={"params": params})


def cmd_indicators(args):
    sym = args.symbol.upper()
    data = api_get("/symbols/%s/financial-indicators" % sym, max_age=args.max_age)
    if args.group:
        needle = args.group.lower()
        data = [r for r in data if needle in (str(r.get("groupName")) + " " + str(r.get("name"))).lower()]
    emit(data, "/symbols/%s/financial-indicators" % sym, args, units=FIN_UNITS)


def cmd_valuation(args):
    sym = args.symbol.upper()
    fundamental = api_get("/symbols/%s/fundamental" % sym, max_age=args.max_age)
    estimated = api_get("/symbols/%s/estimated-price" % sym, max_age=args.max_age)
    emit(
        {"fundamental": fundamental, "estimatedPrice": estimated},
        ["/symbols/%s/fundamental" % sym, "/symbols/%s/estimated-price" % sym],
        args,
        units={
            "marketCap": "VND",
            "sharesOutstanding": "shares",
            "low52Week / high52Week": "VND",
            "dividend": "VND per share",
        },
    )


def simple_symbol_call(path_suffix, units=None):
    def run(args):
        sym = args.symbol.upper()
        path = "/symbols/%s/%s" % (sym, path_suffix)
        data = api_get(path, max_age=args.max_age)
        if isinstance(data, list) and args.limit:
            data = data[: args.limit]
        emit(data, path, args, units=units)

    return run


def cmd_movers(args):
    data = api_get(
        "/symbols/movers",
        {"topType": args.top.capitalize(), "exchange": args.exchange, "count": args.count},
        max_age=args.max_age,
    )
    emit(data, "/symbols/movers", args, units={"data": "tickers only; fetch `fa price` for each to size the move"})


def cmd_contributors(args):
    data = api_get("/symbols/contribute-to-index", {"index": args.index}, max_age=args.max_age)
    emit(data, "/symbols/contribute-to-index", args, units={"value": "index points"})


def cmd_sectors(args):
    """ICB tree, or index statistics. Statistics rows carry 4 digit codes; the tree holds the level."""
    if not args.stats:
        data = api_get("/industries", max_age=args.max_age)
        if args.level:
            data = [row for row in data if row.get("level") == args.level]
        emit(data, "/industries", args)
        return
    if args.level == 1:
        data = [row for row in api_get("/icb/statistics", max_age=args.max_age) or []
                if len(str(row.get("industryCode", ""))) == 2 and row.get("statisticValues")]
        emit(data, "/icb/statistics", args, units={"index": "index points", "value": "VND"})
        return
    data = api_get("/industries/current-stats", max_age=args.max_age) or []
    if args.level:
        tree = api_get("/industries", max_age=args.max_age)
        level_of = {row.get("industryCode"): row.get("level") for row in tree}
        data = [row for row in data if level_of.get(row.get("industryCode")) == args.level]
    if args.change:
        add_change(data, "indexClose", "indexBasic")
    if args.limit:
        data = data[: args.limit]
    if args.change:
        if args.sort and args.sort == "change":
            data.sort(key=lambda r: r.get("changePercent") or 0, reverse=args.desc)
    emit(data, "/industries/current-stats", args, units={"index": "index points", "value": "VND"})


def cmd_sector(args):
    code = args.code
    if args.history:
        data = api_get(
            "/industries/%s/historical-stats" % code,
            {"startDate": iso_day(args.start), "endDate": iso_day(args.end)},
            max_age=args.max_age,
        )
        if args.change:
            add_change(data, "indexClose", "indexBasic")
        emit(data, "/industries/%s/historical-stats" % code, args, units={"index": "index points", "value": "VND"})
        return
    if args.rrg:
        data = api_get(
            "/industries/%s/rrg" % code,
            {"startDate": iso_day(args.start), "endDate": iso_day(args.end)},
            max_age=args.max_age,
        )
        emit(data, "/industries/%s/rrg" % code, args, units={"rs": "relative strength ratio", "rm": "relative momentum ratio"})
        return
    data = api_get("/industries/%s/current-stats" % code, max_age=args.max_age)
    if args.change:
        add_change(data, "indexClose", "indexBasic")
    if isinstance(data, list) and args.limit:
        data = data[: args.limit]
    emit(data, "/industries/%s/current-stats" % code, args, units={"index": "index points", "value": "VND"})


def cmd_macro(args):
    if args.what == "sources":
        data = api_get("/macro-economic/sources", max_age=args.max_age)
        emit(data, "/macro-economic/sources", args)
    elif args.what == "indicators":
        params = {"source": args.source, "search": args.search, "limit": args.limit, "offset": args.offset}
        data = api_get("/macro-economic/indicators", params, max_age=args.max_age)
        emit(data, "/macro-economic/indicators", args)
    elif args.what == "series":
        params = {
            "source": args.source,
            "indicator": args.indicator,
            "search": args.search,
            "frequency": args.frequency,
            "limit": args.limit,
            "offset": args.offset,
        }
        data = api_get("/macro-economic/series", params, max_age=args.max_age)
        emit(data, "/macro-economic/series", args)
    elif args.what == "data":
        if not args.uid and not args.key:
            raise SystemExit("macro data needs --uid or --key from `macro series`")
        key = args.key or args.uid
        params = {"from": iso_day(args.start), "to": iso_day(args.end), "limit": args.limit}
        data = api_get("/macro-economic/series/%s/data" % key, params, max_age=args.max_age)
        emit(data, "/macro-economic/series/%s/data" % key, args)
    elif args.what == "events":
        params = {
            "from": iso_day(args.start),
            "to": iso_day(args.end),
            "scope": args.scope,
            "exposure": args.exposure,
            "limit": args.limit,
        }
        data = api_get("/macro-economic/events", params, max_age=args.max_age)
        emit(data, "/macro-economic/events", args)
    else:
        data = api_get("/macro-data/types", max_age=args.max_age)
        emit(data, "/macro-data/types", args)


def cmd_news(args):
    params = {"type": args.type, "limit": args.limit, "offset": args.offset}
    if args.symbol:
        path = "/symbols/%s/posts" % args.symbol.upper()
    else:
        path = "/posts"
        params["symbol"] = args.symbol
    data = api_get(path, params, max_age=args.max_age)
    emit(data, path, args)


def cmd_reports(args):
    params = {
        "startDate": iso_day(args.start),
        "endDate": iso_day(args.end),
        "symbol": args.symbol.upper() if args.symbol else None,
        "keywords": args.search,
        "categoryID": args.category,
        "limit": args.limit,
    }
    data = api_get("/reports/search", params, max_age=args.max_age)
    if isinstance(data, dict):
        total = data.get("total")
        data = data.get("reports") or []
        args.total = total
    emit(data, "/reports/search", args, extra={"total": getattr(args, "total", None)})


def universe(args):
    """Ticker list for a screen: explicit symbols, a file, or every listing on an exchange."""
    if args.symbols:
        return [s.strip().upper() for s in args.symbols.split(",") if s.strip()]
    if args.sector:
        return [row for row in api_get("/icb/%s/symbols" % args.sector, max_age=86400) or [] if row]
    if args.file:
        with open(os.path.expanduser(args.file)) as fh:
            return [line.strip().upper() for line in fh if line.strip() and not line.startswith("#")]
    instruments = api_get("/instruments", max_age=86400)
    stocks = [i for i in instruments if isinstance(i, dict) and i.get("type") == "stock"]
    if args.exchange:
        stocks = [i for i in stocks if i.get("exchange") == args.exchange]
    return [i["symbol"] for i in stocks]


def indicator_row(symbol):
    try:
        rows = api_get("/symbols/%s/financial-indicators" % symbol, max_age=43200)
    except ApiError:
        return None
    row = {"symbol": symbol}
    for item in rows or []:
        name = item.get("shortName") or item.get("name")
        if name:
            row[name] = item.get("value")
    return row


def matches_where(row, clauses):
    for clause in clauses:
        field, op, raw = clause
        value = row.get(field)
        if value is None:
            return False
        try:
            target = float(raw)
            value = float(value)
        except (TypeError, ValueError):
            return False
        if op == "<" and not value < target:
            return False
        if op == "<=" and not value <= target:
            return False
        if op == ">" and not value > target:
            return False
        if op == ">=" and not value >= target:
            return False
        if op == "=" and not value == target:
            return False
    return True


def parse_where(expr, fields):
    """Parse 'P/E<15' or 'ROE>15,P/B<2' against known indicator names."""
    clauses = []
    for part in (expr or "").split(","):
        part = part.strip()
        if not part:
            continue
        for op in ("<=", ">=", "<", ">", "="):
            if op in part:
                left, right = part.split(op, 1)
                field = match_field(left.strip(), fields)
                if not field:
                    raise SystemExit("unknown field %r; available: %s" % (left.strip(), ", ".join(fields)))
                clauses.append((field, op, right.strip()))
                break
        else:
            raise SystemExit("cannot parse --where clause %r" % part)
    return clauses


def match_field(name, fields):
    for field in fields:
        if field.lower() == name.lower():
            return field
    for field in fields:
        if field.lower().replace("/", "").replace(" ", "") == name.lower().replace("/", "").replace(" ", ""):
            return field
    return None


def cmd_screen(args):
    """Rank a universe on the 20 ratio fields FireAnt computes per symbol."""
    symbols = universe(args)
    if not symbols:
        raise SystemExit("empty universe")
    out = []
    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(indicator_row, symbol): symbol for symbol in symbols}
        for future in as_completed(futures):
            done += 1
            if sys.stderr.isatty() and done % 10 == 0:
                sys.stderr.write("\r%d/%d" % (done, len(symbols)))
            row = future.result()
            if row:
                out.append(row)
    if sys.stderr.isatty():
        sys.stderr.write("\r")
    fields = sorted({k for row in out for k in row if k != "symbol"})
    if args.where:
        clauses = parse_where(args.where, fields)
        out = [row for row in out if matches_where(row, clauses)]
    if args.tradeable:
        missing = {row["symbol"] for row in out if row.get("P/E") is None}
        out = [row for row in out if row["symbol"] not in missing]
    if args.sort:
        key = match_field(args.sort, fields)
        if not key:
            raise SystemExit("unknown sort field; available: %s" % ", ".join(fields))
        out.sort(key=lambda r: (r.get(key) is None, r.get(key) or 0), reverse=args.desc)
    if args.limit:
        out = out[: args.limit]
    keep = ["symbol"] + [match_field(f, fields) or f for f in (args.fields.split(",") if args.fields else fields)]
    keep = [k for k in keep if k == "symbol" or k in fields]
    out = [{k: row.get(k) for k in keep} for row in out]
    emit(
        out,
        ["/symbols/{symbol}/financial-indicators", "/instruments"],
        args,
        units={"ratio fields": "percent where the name ends in (%) or is a ratio; multiples otherwise"},
        extra={"screened": done, "matched": len(out)},
    )


def read_positions(path):
    """CSV with a header row: symbol,quantity[,cost]. Quantity in shares, cost in VND per share."""
    import csv

    rows = []
    with open(os.path.expanduser(path), newline="") as fh:
        for row in csv.DictReader(fh):
            symbol = (row.get("symbol") or "").strip().upper()
            if not symbol or symbol.startswith("#"):
                continue
            try:
                quantity = float(row.get("quantity") or 0)
            except ValueError:
                continue
            cost = row.get("cost")
            rows.append({"symbol": symbol, "quantity": quantity, "cost": float(cost) if cost else None})
    return rows


def last_close(symbol):
    data = api_get(
        "/symbols/%s/historical-quotes" % symbol,
        {"startDate": (now_local().date() - dt.timedelta(days=15)).isoformat(),
         "endDate": now_local().date().isoformat(),
         "limit": 1},
        max_age=300,
    )
    row = (data or [None])[0]
    if not row:
        return None
    return {"symbol": symbol, "date": row.get("date"), "close_vnd": (row.get("priceClose") or 0) * (row.get("unit") or 0)}


def cmd_portfolio(args):
    positions = read_positions(args.file)
    if not positions:
        raise SystemExit("no positions in %s; expected a header row symbol,quantity[,cost]" % args.file)
    prices = {}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for quote in pool.map(last_close, [p["symbol"] for p in positions]):
            if quote:
                prices[quote["symbol"]] = quote
    total = sum((prices.get(p["symbol"], {}).get("close_vnd") or 0) * p["quantity"] for p in positions)
    for p in positions:
        quote = prices.get(p["symbol"]) or {}
        close = quote.get("close_vnd")
        p["price_date"] = (quote.get("date") or "")[:10] or None
        p["price_vnd"] = close
        p["value_vnd"] = round(close * p["quantity"]) if close else None
        p["weightPercent"] = round((p["value_vnd"] or 0) / total * 100, 2) if total else None
        if close and p.get("cost"):
            p["pnl_vnd"] = round((close - p["cost"]) * p["quantity"])
            p["pnlPercent"] = round((close / p["cost"] - 1) * 100, 2)
    positions.sort(key=lambda r: r.get("value_vnd") or 0, reverse=True)
    emit(
        positions,
        ["/symbols/{symbol}/historical-quotes"],
        args,
        units={"price_vnd": "VND", "value_vnd": "VND", "cost": "VND per share", "quantity": "shares"},
        extra={"total_value_vnd": round(total), "positions": len(positions), "missing_prices": [p["symbol"] for p in positions if not p.get("price_vnd")]},
    )


def cmd_events(args):
    sym = args.symbol.upper()
    params = {"startDate": iso_day(args.start), "endDate": iso_day(args.end)}
    data = api_get("/symbols/%s/timescale-marks" % sym, params, max_age=args.max_age)
    emit(data, "/symbols/%s/timescale-marks" % sym, args, extra={"params": params})


# ------------------------------------------------------------------- main


def build_parser():
    p = argparse.ArgumentParser(prog="fa", description="Vietnam market data CLI on the FireAnt API")
    p.add_argument("--pretty", action="store_true", help="indent JSON")
    p.add_argument("--select", help="comma separated fields to keep on list rows")
    p.add_argument("--max-age", type=int, default=0, help="reuse a cached response younger than N seconds")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--pretty", action="store_true", default=argparse.SUPPRESS, help="indent JSON")
    common.add_argument("--select", default=argparse.SUPPRESS, help="comma separated fields to keep on list rows")
    common.add_argument("--max-age", type=int, default=argparse.SUPPRESS, help="reuse a cached response younger than N seconds")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("auth", parents=[common]).set_defaults(func=cmd_auth)

    g = sub.add_parser("get", help="raw GET passthrough to any FireAnt path", parents=[common])
    g.add_argument("path")
    g.add_argument("--query", action="append", metavar="KEY=VALUE")
    g.set_defaults(func=cmd_get)

    s = sub.add_parser("search", help="resolve a name or ticker", parents=[common])
    s.add_argument("keywords")
    s.set_defaults(func=cmd_search)

    s = sub.add_parser("symbol", help="listing info for one ticker", parents=[common])
    s.add_argument("symbol")
    s.set_defaults(func=cmd_symbol)

    s = sub.add_parser("price", help="historical OHLCV", parents=[common])
    s.add_argument("symbol")
    s.add_argument("--from", dest="start", default="-30d")
    s.add_argument("--to", dest="end", default="today")
    s.add_argument("--limit", type=int, default=200)
    s.add_argument("--offset", type=int)
    s.add_argument("--vnd", action="store_true", help="return prices multiplied by the quote unit (VND)")
    s.add_argument("--change", action="store_true", help="add changePercent against the reference price")
    s.set_defaults(func=cmd_price)

    s = sub.add_parser("financials", help="full financial data by period", parents=[common])
    s.add_argument("symbol")
    s.add_argument("--period", default="Y")
    s.add_argument("--count", type=int, default=3)
    s.add_argument("--fields", help="only these financialValues keys, e.g. TotalRevenue,NetProfit,ROE")
    s.set_defaults(func=cmd_financials)

    s = sub.add_parser("statement", help="balance sheet / income statement line items", parents=[common])
    s.add_argument("symbol")
    s.add_argument("--statement", default="IS", choices=["BS", "IS"])
    s.add_argument("--period", default="Y", choices=["Y", "Q"])
    s.add_argument("--count", type=int, default=4)
    s.set_defaults(func=cmd_statement)

    s = sub.add_parser("indicators", help="valuation and profitability ratios", parents=[common])
    s.add_argument("symbol")
    s.add_argument("--group", help="filter by group or name substring, e.g. dinh gia")
    s.set_defaults(func=cmd_indicators)

    s = sub.add_parser("valuation", help="market cap, 52 week range, model prices", parents=[common])
    s.add_argument("symbol")
    s.set_defaults(func=cmd_valuation)

    s = sub.add_parser("holders", help="major shareholders", parents=[common])
    s.add_argument("symbol")
    s.add_argument("--limit", type=int)
    s.set_defaults(func=simple_symbol_call("holders"))

    s = sub.add_parser("officers", help="board and management", parents=[common])
    s.add_argument("symbol")
    s.add_argument("--limit", type=int)
    s.set_defaults(func=simple_symbol_call("officers"))

    s = sub.add_parser("subsidiaries", help="subsidiaries and associates", parents=[common])
    s.add_argument("symbol")
    s.add_argument("--limit", type=int)
    s.set_defaults(func=simple_symbol_call("subsidiaries"))

    s = sub.add_parser("insiders", help="transactions by major shareholders", parents=[common])
    s.add_argument("symbol")
    s.add_argument("--limit", type=int, default=20)
    s.set_defaults(func=simple_symbol_call("holder-transactions"))

    s = sub.add_parser("events", help="corporate timeline: filings, dividends, AGM dates", parents=[common])
    s.add_argument("symbol")
    s.add_argument("--from", dest="start", default="-365d")
    s.add_argument("--to", dest="end", default="today")
    s.set_defaults(func=cmd_events)

    s = sub.add_parser("dividends", help="annual dividend history", parents=[common])
    s.add_argument("symbol")
    s.add_argument("--limit", type=int)
    s.set_defaults(func=simple_symbol_call("dividends"))

    s = sub.add_parser("movers", help="top gainers, losers or actives", parents=[common])
    s.add_argument("--top", default="gainers", choices=["gainers", "losers", "actives"])
    s.add_argument("--exchange", choices=["HSX", "HNX", "UPCOM"])
    s.add_argument("--count", type=int, default=15)
    s.set_defaults(func=cmd_movers)

    s = sub.add_parser("contributors", help="names moving an index, in index points", parents=[common])
    s.add_argument("--index", default="VNINDEX")
    s.set_defaults(func=cmd_contributors)

    s = sub.add_parser("sectors", help="industry list or current statistics", parents=[common])
    s.add_argument("--stats", action="store_true", help="current stats instead of the ICB tree")
    s.add_argument("--level", type=int, choices=[1, 2, 3, 4])
    s.add_argument("--change", action="store_true", help="add changePercent and allow --sort change")
    s.add_argument("--sort", choices=["change"])
    s.add_argument("--desc", action="store_true")
    s.add_argument("--limit", type=int)
    s.set_defaults(func=cmd_sectors)

    s = sub.add_parser("sector", help="one industry: stats or relative rotation", parents=[common])
    s.add_argument("code")
    s.add_argument("--rrg", action="store_true", help="relative rotation series instead of today's stats")
    s.add_argument("--history", action="store_true", help="daily stats series for the industry")
    s.add_argument("--change", action="store_true", help="add changePercent against the reference price")
    s.add_argument("--from", dest="start", default="-90d")
    s.add_argument("--to", dest="end", default="today")
    s.add_argument("--limit", type=int)
    s.set_defaults(func=cmd_sector)

    s = sub.add_parser("macro", help="macro sources, indicators, series, observations, events", parents=[common])
    s.add_argument("what", choices=["types", "sources", "indicators", "series", "data", "events"])
    s.add_argument("--source")
    s.add_argument("--indicator")
    s.add_argument("--search")
    s.add_argument("--frequency")
    s.add_argument("--uid")
    s.add_argument("--key")
    s.add_argument("--from", dest="start")
    s.add_argument("--to", dest="end")
    s.add_argument("--scope")
    s.add_argument("--exposure")
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--offset", type=int)
    s.set_defaults(func=cmd_macro)

    s = sub.add_parser("news", help="community and news posts, optionally for one ticker", parents=[common])
    s.add_argument("symbol", nargs="?")
    s.add_argument("--type", type=int, choices=[0, 1], help="0 social, 1 news")
    s.add_argument("--limit", type=int, default=15)
    s.add_argument("--offset", type=int)
    s.set_defaults(func=cmd_news)

    s = sub.add_parser("reports", help="analyst report search", parents=[common])
    s.add_argument("--from", dest="start", default="-30d")
    s.add_argument("--to", dest="end", default="today")
    s.add_argument("--symbol")
    s.add_argument("--search")
    s.add_argument("--category", type=int)
    s.add_argument("--limit", type=int, default=20)
    s.set_defaults(func=cmd_reports)

    s = sub.add_parser("portfolio", help="value a positions CSV and size each weight", parents=[common])
    s.add_argument("file")
    s.add_argument("--workers", type=int, default=8)
    s.set_defaults(func=cmd_portfolio)

    s = sub.add_parser("screen", help="rank the whole market on latest annual figures", parents=[common])
    s.add_argument("--symbols", help="comma separated tickers, overrides the exchange universe")
    s.add_argument("--file", help="file with one ticker per line")
    s.add_argument("--sector", help="ICB industry code, e.g. 3010 for banks (see `fa get /icb`)")
    s.add_argument("--exchange", choices=["HSX", "HNX", "UPCOM"])
    s.add_argument("--fields", help="columns to keep, e.g. P/E,P/B,ROE")
    s.add_argument("--where", help="filter, e.g. 'P/E<15,ROE>15'")
    s.add_argument("--tradeable", action="store_true", help="drop symbols with no P/E")
    s.add_argument("--sort")
    s.add_argument("--desc", action="store_true")
    s.add_argument("--limit", type=int, default=30)
    s.add_argument("--workers", type=int, default=8)
    s.set_defaults(func=cmd_screen)

    return p


def glue_negative_offsets(argv):
    """Let `--from -30d` parse; argparse reads a leading dash as another option."""
    out = []
    i = 0
    while i < len(argv):
        token = argv[i]
        if token.startswith("--") and token in ("--from", "--to") and i + 1 < len(argv):
            value = argv[i + 1]
            if re.match(r"^-\d+[dwmy]$", value):
                out.append(token + "=" + value)
                i += 2
                continue
        out.append(token)
        i += 1
    return out


def main(argv):
    args = build_parser().parse_args(glue_negative_offsets(argv))
    try:
        args.func(args)
    except ApiError as exc:
        json.dump(
            {
                "source": "fireant",
                "error": str(exc),
                "status": exc.status,
                "endpoint": exc.path,
                "hint": "check the path against references/fireant-api.md, or run `fa get <path>`",
            },
            sys.stdout,
            ensure_ascii=False,
            indent=2,
        )
        sys.stdout.write("\n")
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
