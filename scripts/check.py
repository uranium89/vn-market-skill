#!/usr/bin/env python3
"""Validate the skill: frontmatter, links, and every endpoint named in the docs.

Run from the repo root:  python3 scripts/check.py

The endpoint check reads the live Swagger and fails when a path in the docs no
longer exists, so a doc cannot drift away from the API it describes.
"""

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
    if ":" in block.split("description:", 1)[-1][:200] and "description:" in block:
        pass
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


def main():
    files = list(markdown_files())
    text = check_frontmatter()
    check_links(files)
    check_endpoints(files, load_swagger())
    check_cli()
    check_coverage(text)

    for message in warnings:
        print("warn  " + message)
    for message in errors:
        print("error " + message)
    print("%d markdown files, %d errors, %d warnings" % (len(files), len(errors), len(warnings)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
