#!/usr/bin/env python3
"""Deep GitHub harvest: code-search -> collect unique files -> fetch RAW content -> extract ALL
hackerone embedded_submissions URLs (catches URLs the text-match fragment missed)."""
import json, re, time, subprocess, urllib.request, urllib.parse, urllib.error

TOKEN = re.search(r'ghp_[A-Za-z0-9]+',
    subprocess.check_output("git -C /home/hunter/new_agent remote get-url origin", shell=True).decode()).group(0)
BASE = "/home/hunter/new_agent/targets/hackerone-embeded/sources"
URL_RE = re.compile(r'hackerone\.com/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/embedded_submissions/(?:new|script)')
BLOB_RE = re.compile(r'github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+?)(?:#|$)')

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
    "embedded_submissions extension:json",
]

def gh(url, accept="application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"Authorization": f"token {TOKEN}",
        "Accept": accept, "User-Agent": "osint-harvest"})
    for _ in range(4):
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 429): time.sleep(25); continue
            return None
        except Exception:
            time.sleep(5); continue
    return None

files = {}   # (owner,repo,ref,path) -> html_url
for q in QUERIES:
    d = gh("https://api.github.com/search/code?" + urllib.parse.urlencode({"q": q, "per_page": 100, "page": 1}))
    if not d: time.sleep(6); continue
    j = json.loads(d); total = j.get("total_count", 0)
    print(f"[q] {q!r} total={total}", flush=True)
    pages = min(10, (total + 99)//100) if total else 0
    for page in range(1, pages+1):
        if page > 1:
            d = gh("https://api.github.com/search/code?" + urllib.parse.urlencode({"q": q, "per_page": 100, "page": page}))
            if not d: break
            j = json.loads(d)
        for it in j.get("items", []):
            hurl = it.get("html_url", "")
            m = BLOB_RE.search(hurl)
            if m:
                owner, repo, ref, path = m.group(1), m.group(2), m.group(3), m.group(4)
                files[(owner, repo, ref, path)] = hurl
        print(f"    page {page}/{pages} uniq_files={len(files)}", flush=True)
        time.sleep(6)
    time.sleep(3)

print(f"[*] {len(files)} unique files; fetching raw content...", flush=True)
rows = {}     # url -> "repo::path"
for i, ((owner, repo, ref, path), hurl) in enumerate(sorted(files.items())):
    raw = f"https://raw.githubusercontent.com/{owner}/{repo}/{ref}/{urllib.parse.quote(path)}"
    body = gh(raw, accept="application/vnd.github.raw")
    if body:
        for u in URL_RE.findall(body.decode("utf-8", "replace")):
            full = "https://" + u
            rows.setdefault(full, f"{owner}/{repo}::{path}")
    if i % 25 == 0:
        print(f"    fetched {i}/{len(files)} raw; urls={len(rows)}", flush=True)
    time.sleep(0.7)

with open(f"{BASE}/gh_urls.tsv", "w") as f:
    for u in sorted(rows):
        f.write(f"{u}\t{rows[u]}\n")
with open(f"{BASE}/gh_files.txt", "w") as f:
    for (owner, repo, ref, path), hurl in sorted(files.items()):
        f.write(f"{owner}/{repo}\t{path}\t{hurl}\n")
print(f"[done] {len(rows)} embedded urls from {len(files)} files -> gh_urls.tsv", flush=True)
