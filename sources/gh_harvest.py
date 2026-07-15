#!/usr/bin/env python3
"""Harvest HackerOne embedded-submission URLs from GitHub code search (authenticated).
Captures each URL + the source repo/file that referenced it (attribution).
Output: sources/gh_urls.tsv  (url \t source_repo \t source_path \t source_html_url)
"""
import json, re, time, subprocess, urllib.request, urllib.parse, sys

TOKEN = subprocess.check_output(
    "git -C /home/hunter/new_agent remote get-url origin", shell=True
).decode().strip()
import re as _re
m = _re.search(r'ghp_[A-Za-z0-9]+', TOKEN)
TOKEN = m.group(0) if m else ""

OUT = "/home/hunter/new_agent/targets/hackerone-embeded/sources/gh_urls.tsv"
URL_RE = re.compile(r'https?://hackerone\.com/[0-9a-fA-F\-]{8,}/embedded_submissions/(?:new|script)')

QUERIES = [
    "embedded_submissions hackerone.com",
    "embedded_submissions/new",
    "embedded_submissions/script",
    "hackerone.com embedded_submissions",
    "embedded_submissions filename:security.txt",
    "embedded_submissions path:.well-known",
    "embedded_submissions extension:txt",
    "embedded_submissions extension:html",
    "embedded_submissions extension:md",
    "hackerone embedded_submissions new",
]

def api(q, page):
    url = "https://api.github.com/search/code?" + urllib.parse.urlencode(
        {"q": q, "per_page": 100, "page": page})
    req = urllib.request.Request(url, headers={
        "Authorization": f"token {TOKEN}",
        "Accept": "application/vnd.github.text-match+json",
        "User-Agent": "osint-harvest"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                time.sleep(20); continue
            return {"_err": e.code}
        except Exception as ex:
            time.sleep(5); continue
    return {"_err": "retry-exhausted"}

rows = {}   # url -> (repo, path, html_url)
for q in QUERIES:
    first = api(q, 1)
    total = first.get("total_count", 0)
    print(f"[q] {q!r} total={total} msg={first.get('message','')}", flush=True)
    if "_err" in first:
        time.sleep(8); continue
    pages = min(10, (total + 99) // 100) if total else 0
    for page in range(1, pages + 1):
        d = first if page == 1 else api(q, page)
        items = d.get("items", [])
        for it in items:
            repo = it.get("repository", {}).get("full_name", "")
            path = it.get("path", "")
            hurl = it.get("html_url", "")
            frags = " ".join(m.get("fragment", "") for m in it.get("text_matches", []))
            for u in URL_RE.findall(frags):
                if u not in rows:
                    rows[u] = (repo, path, hurl)
        print(f"    page {page}/{pages} items={len(items)} cum_urls={len(rows)}", flush=True)
        time.sleep(6)
    time.sleep(4)

with open(OUT, "w") as f:
    for u in sorted(rows):
        repo, path, hurl = rows[u]
        f.write(f"{u}\t{repo}\t{path}\t{hurl}\n")
print(f"[done] wrote {len(rows)} urls -> {OUT}", flush=True)
