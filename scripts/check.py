#!/usr/bin/env python3
"""Validate the skill: frontmatter, links, and every endpoint named in the docs.

Run from the repo root:  python3 scripts/check.py

The endpoint check reads the live Swagger and fails when a path in the docs no
longer exists, so a doc cannot drift away from the API it describes.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(os.environ.get("VN_MARKET_CACHE") or os.path.expanduser("~/.cache/vn-market"), "swagger.json")
SWAGGER = "https://api.fireant.vn/swagger/docs/v1"
PLACEHOLDER = re.compile(r"\{[^}/]+\}")
LINK = re.compile(r"\[[^\]]*\]\(([^)#]+?)\)")
ENDPOINT = re.compile(
    r"`(/(?:[a-z0-9][a-z0-9\-{}]*)(?:/[a-z0-9\-{}._]+)*)`"
    r"|(?:GET|POST|PUT|DELETE)\s+`?(/[a-z0-9][a-z0-9\-{}/._]*)`?"
)
IGNORED_PREFIX = ("/me/", "/broker-users/", "/v2/broker-users/", "/admin/", "/mxv/", "/excel/")

errors = []
warnings = []


def fail(message):
    errors.append(message)


def load_swagger():
    try:
        if os.path.exists(CACHE) and time.time() - os.path.getmtime(CACHE) < 7 * 86400:
            with open(CACHE) as fh:
                return json.load(fh)
    except (OSError, ValueError):
        pass
    try:
        with urllib.request.urlopen(SWAGGER, timeout=60) as resp:
            payload = json.load(resp)
    except Exception as exc:  # network is optional for local edits
        warnings.append("swagger unavailable (%s); endpoint check skipped" % exc)
        return None
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE, "w") as fh:
        json.dump(payload, fh)
    return payload


def markdown_files():
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__")]
        for name in files:
            if name.endswith(".md"):
                yield os.path.join(base, name)


def check_version(block):
    match = re.search(r"^version:\s*(\d+\.\d+\.\d+)\s*$", block, re.M)
    if not match:
        fail("SKILL.md: frontmatter needs version: X.Y.Z")
        return
    version = match.group(1)
    changelog = os.path.join(ROOT, "CHANGELOG.md")
    if not os.path.exists(changelog):
        fail("CHANGELOG.md is missing")
        return
    with open(changelog) as fh:
        first = re.search(r"^## \[?(\d+\.\d+\.\d+)\]?", fh.read(), re.M)
    if not first:
        fail("CHANGELOG.md has no version heading")
    elif first.group(1) != version:
        fail("CHANGELOG.md top entry is %s but SKILL.md says %s" % (first.group(1), version))


def check_frontmatter():
    path = os.path.join(ROOT, "SKILL.md")
    with open(path) as fh:
        text = fh.read()
    if not text.startswith("---\n"):
        fail("SKILL.md: missing frontmatter")
        return text
    end = text.find("\n---", 4)
    if end < 0:
        fail("SKILL.md: frontmatter is not closed")
        return text
    block = text[4:end]
    for field in ("name", "description"):
        if not re.search(r"^%s:\s*\S" % field, block, re.M):
            fail("SKILL.md: frontmatter needs a non empty %r" % field)
    check_version(block)
    return text


def check_links(files):
    for path in files:
        with open(path) as fh:
            text = fh.read()
        for target in LINK.findall(text):
            target = target.strip()
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = os.path.normpath(os.path.join(os.path.dirname(path), target))
            if not os.path.exists(resolved):
                fail("%s: broken link to %s" % (os.path.relpath(path, ROOT), target))


def check_endpoints(files, swagger):
    if not swagger:
        return
    known = {PLACEHOLDER.sub("{}", path.rstrip("/")) for path in swagger.get("paths", {})}
    seen = set()
    for path in files:
        with open(path) as fh:
            text = fh.read()
        for match in ENDPOINT.finditer(text):
            candidate = next((group for group in match.groups() if group), "")
            candidate = candidate.split("?")[0].rstrip("/")
            if candidate.startswith(IGNORED_PREFIX) or candidate.startswith("/swagger") or candidate.count("/") < 2:
                continue
            normalized = PLACEHOLDER.sub("{}", candidate)
            if normalized in seen:
                continue
            seen.add(normalized)
            if normalized not in known:
                fail("%s: endpoint not in Swagger: %s" % (os.path.relpath(path, ROOT), candidate))
    if len(seen) < 20:
        warnings.append("only %d distinct endpoints named; expected more" % len(seen))


def check_cli():
    fa = os.path.join(ROOT, "scripts", "fa.py")
    result = subprocess.run([sys.executable, fa, "--help"], capture_output=True, text=True)
    if result.returncode != 0:
        fail("scripts/fa.py --help failed: %s" % result.stderr.strip()[:300])
        return
    for script in ("report.py", "chart.py"):
        path = os.path.join(ROOT, "scripts", script)
        probe = subprocess.run([sys.executable, path, "--help"], capture_output=True, text=True)
        if probe.returncode not in (0, 2):  # chart.py has no CLI; a clean exit code is enough
            fail("scripts/%s is not importable: %s" % (script, probe.stderr.strip()[:200]))
    subcommands = re.findall(r"^\s{2,}([a-z][a-z\-]+)\s{2,}", result.stdout, re.M)
    for name in subcommands:
        run = subprocess.run([sys.executable, fa, name, "--help"], capture_output=True, text=True)
        if run.returncode != 0:
            fail("scripts/fa.py %s --help failed: %s" % (name, run.stderr.strip()[:300]))


def check_coverage(text):
    for folder in ("playbooks", "principles", "references"):
        dirpath = os.path.join(ROOT, folder)
        for name in sorted(os.listdir(dirpath)) if os.path.isdir(dirpath) else []:
            if not name.endswith(".md"):
                continue
            relative = "%s/%s" % (folder, name)
            if relative not in text:
                warnings.append("%s is not referenced from SKILL.md" % relative)


def check_live():
    """Assert the unit and identity invariants the docs promise, against real data."""
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import datetime as dt

    import fa
    import pack

    try:
        fa.token()
    except Exception as exc:
        fail("live: anonymous login failed: %s" % str(exc)[:120])
        return
    print("ok    live: anonymous login")

    today = fa.now_local().date()
    try:
        quotes = fa.api_get("/symbols/VCB/historical-quotes",
                            {"startDate": (today - dt.timedelta(days=20)).isoformat(),
                             "endDate": today.isoformat(), "limit": 20}, max_age=0, retries=6)
    except Exception as exc:
        fail("live: quote call failed: %s" % str(exc)[:120])
        return
    rows = [row for row in (quotes or []) if (row.get("totalVolume") or 0) > 0]
    if not rows:
        fail("live: no traded session in the last 20 days for VCB")
        return
    quote = rows[0]
    unit = quote.get("unit") or 1
    close_vnd = quote["priceClose"] * unit

    try:
        fundamental = fa.api_get("/symbols/VCB/fundamental", max_age=0, retries=6)
    except Exception as exc:
        fail("live: fundamental call failed: %s" % str(exc)[:120])
        return
    implied = fundamental["marketCap"] / fundamental["sharesOutstanding"]
    gap = abs(implied - close_vnd) / close_vnd
    if gap > 0.10:
        fail("live: marketCap/shares implies %,.0f VND but close is %,.0f VND (%.1f%% apart)" % (implied, close_vnd, gap * 100))
    else:
        print("ok    live: price unit, implied %.0f VND vs close %.0f VND" % (implied, close_vnd))

    traded = quote.get("totalValue") / quote.get("totalVolume")
    average = quote.get("priceAverage") * unit
    if average and abs(traded - average) / average > 0.10:
        fail("live: totalValue/totalVolume is %.0f but priceAverage is %.0f VND" % (traded, average))
    else:
        print("ok    live: turnover identity, %.0f vs %.0f VND" % (traded, average))

    try:
        annual = fa.api_get("/symbols/VCB/financial-data", {"type": "Y", "count": 2}, max_age=0, retries=6)
    except Exception as exc:
        fail("live: financial-data call failed: %s" % str(exc)[:120])
        return
    years = pack.per_year(pack.year_series(annual), is_bank=True)
    if not years:
        fail("live: no annual rows for VCB")
    else:
        last = years[-1]
        if last.get("roe_pct") is not None and last.get("roe_calc_pct") is not None:
            delta = abs(last["roe_pct"] - last["roe_calc_pct"])
            if delta > 0.2:
                fail("live: ROE raw %.2f%% and computed %.2f%% disagree" % (last["roe_pct"], last["roe_calc_pct"]))
            else:
                print("ok    live: ROE identity, %.2f%% raw vs %.2f%% computed" % (last["roe_pct"], last["roe_calc_pct"]))
        if last.get("fcf") is not None and last.get("cfo") is not None and last.get("capex") is not None:
            identity = last["cfo"] - last["capex"]
            tolerance = max(1e6, abs(last["cfo"]) * 0.02)
            if abs(last["fcf"] - identity) > tolerance:
                fail("live: FCF %.0f is not CFO minus capex %.0f" % (last["fcf"], identity))
            else:
                print("ok    live: FCF identity holds")

    summary = pack.summarise(years)
    labels = pack.signals(years, summary, "Bank")
    buffett = pack.buffett(years, summary, fundamental.get("marketCap"), None, 0.12, "Bank")
    for key in ("tests", "moat", "owner_earnings", "one_dollar_test", "predictability",
                "red_flags", "valuation"):
        if key not in buffett:
            fail("live: buffett block missing %s" % key)
    if buffett["score"]["passed"] > buffett["score"]["computable"]:
        fail("live: buffett score passes more tests than it can compute")
    print("ok    live: buffett block, %d of %d tests computable"
          % (buffett["score"]["passed"], buffett["score"]["computable"]))
    for key in ("fcf", "capex", "dividends", "balance_sheet", "dilution", "promises",
                "rate_sensitivity", "fx_sensitivity"):
        if key not in labels or not labels[key].get("label"):
            fail("live: signals missing %s" % key)
    print("ok    live: signals complete")


def main():
    parser = argparse.ArgumentParser(description="Validate the skill and, with --live, the live API invariants")
    parser.add_argument("--live", action="store_true", help="also run network checks against the FireAnt API")
    args = parser.parse_args()
    files = list(markdown_files())
    text = check_frontmatter()
    check_links(files)
    check_endpoints(files, load_swagger())
    check_cli()
    check_coverage(text)
    if args.live:
        check_live()

    for message in warnings:
        print("warn  " + message)
    for message in errors:
        print("error " + message)
    print("%d markdown files, %d errors, %d warnings" % (len(files), len(errors), len(warnings)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
