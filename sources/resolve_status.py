#!/usr/bin/env python3
"""Resolve live/not-live status for each embedded-submission UUID (cached, re-runnable)."""
import re, json, os, time, urllib.request, urllib.error

BASE = "/home/hunter/new_agent/targets/hackerone-embeded"
CACHE = f"{BASE}/sources/status_cache.json"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/125 Safari/537.36"

cache = {}
if os.path.exists(CACHE):
    try: cache = json.load(open(CACHE))
    except Exception: cache = {}

uuids = []
p = f"{BASE}/embedded-submission-urls.txt"
if os.path.exists(p):
    for line in open(p):
        m = re.search(r'([0-9a-f-]{36})', line)
        if m: uuids.append(m.group(1))

def status(u):
    url = f"https://hackerone.com/{u}/embedded_submissions/new"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            html = r.read().decode("utf-8", "replace")
    except Exception:
        return "error"
    if "Program not live" in html: return "not_live"
    if "teams-embedded_submissions" in html or "<title>HackerOne</title>" in html: return "live"
    return "unknown"

new = 0
for i, u in enumerate(uuids):
    if u in cache and cache[u] in ("live", "not_live"):
        continue
    cache[u] = status(u); new += 1
    if new % 20 == 0:
        json.dump(cache, open(CACHE, "w"))
        print(f"  resolved {new} new (i={i}/{len(uuids)})", flush=True)
    time.sleep(0.7)

json.dump(cache, open(CACHE, "w"))
live = sum(1 for u in uuids if cache.get(u) == "live")
notlive = sum(1 for u in uuids if cache.get(u) == "not_live")
err = sum(1 for u in uuids if cache.get(u) not in ("live", "not_live"))
print(f"[done] total={len(uuids)} live={live} not_live={notlive} other={err}")
