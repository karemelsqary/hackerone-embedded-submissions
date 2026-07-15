#!/usr/bin/env python3
"""Finalize: merge wayback+github, join live/not-live status, emit master files + README."""
import re, os, json, glob, datetime

BASE = "/home/hunter/new_agent/targets/hackerone-embeded"
SRC = f"{BASE}/sources"
UUID = r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
RE = re.compile(r'hackerone\.com/(' + UUID + r')/embedded_submissions/(new|script)')

data = {}
def add(u, variant, source):
    u = u.lower()
    d = data.setdefault(u, {"sources": set(), "variants": set()})
    d["sources"].add(source); d["variants"].add(variant)

for wf in ["wayback_embedded.txt", "wayback_embedded2.txt"]:
    p = f"{SRC}/{wf}"
    if os.path.exists(p):
        for line in open(p, errors="replace"):
            for m in RE.finditer(line): add(m.group(1), m.group(2), "wayback")

p = f"{SRC}/gh_urls.tsv"
gh_attrib = {}
if os.path.exists(p):
    for line in open(p, errors="replace"):
        m = RE.search(line)
        if m:
            add(m.group(1), m.group(2), "github")
            parts = line.strip().split("\t")
            if len(parts) > 1: gh_attrib[m.group(1).lower()] = parts[-1]

# also fold in the first (text-match) harvest if present
for p in glob.glob(f"{SRC}/gh_code_p*.json"):
    try:
        j = json.load(open(p))
        for it in j.get("items", []):
            for tm in it.get("text_matches", []):
                for m in RE.finditer(tm.get("fragment", "")): add(m.group(1), m.group(2), "github")
    except Exception: pass

status = {}
sc = f"{SRC}/status_cache.json"
if os.path.exists(sc):
    try: status = json.load(open(sc))
    except Exception: status = {}

uuids = sorted(data)
with open(f"{BASE}/embedded-submission-urls.txt", "w") as f:
    for u in uuids: f.write(f"https://hackerone.com/{u}/embedded_submissions/new\n")

live_uuids = [u for u in uuids if status.get(u) == "live"]
with open(f"{BASE}/embedded-submission-urls-LIVE.txt", "w") as f:
    for u in live_uuids: f.write(f"https://hackerone.com/{u}/embedded_submissions/new\n")

with open(f"{BASE}/embedded-submission-urls.tsv", "w") as f:
    f.write("embedded_submission_url\tuuid\tstatus\tsources\tvariants\tgithub_source\n")
    for u in uuids:
        d = data[u]
        f.write("\t".join([
            f"https://hackerone.com/{u}/embedded_submissions/new", u,
            status.get(u, "unresolved"),
            ",".join(sorted(d["sources"])), ",".join(sorted(d["variants"])),
            gh_attrib.get(u, "")]) + "\n")

by_src = {}
for u in uuids:
    for s in data[u]["sources"]: by_src[s] = by_src.get(s, 0) + 1
n_live = sum(1 for u in uuids if status.get(u) == "live")
n_not = sum(1 for u in uuids if status.get(u) == "not_live")
n_unres = len(uuids) - n_live - n_not
today = datetime.date(2026, 7, 15).isoformat()

readme = f"""# HackerOne Embedded-Submission Form URLs

A collected, de-duplicated corpus of **HackerOne embedded-submission form URLs** — the
`https://hackerone.com/<UUID>/embedded_submissions/new` links that organisations put in their
`/.well-known/security.txt`, `/security` pages, and vulnerability-disclosure pages so anyone can
report a bug to their program **without a HackerOne account**. The `<UUID>` is the program's
embedded-submission identifier.

_Collected {today}. Public data only (archives + public repos + search indexes)._

## Files
| File | What |
|---|---|
| `embedded-submission-urls.txt` | **Master list** — every unique embedded-submission URL ({len(uuids)}) |
| `embedded-submission-urls-LIVE.txt` | Only the forms currently **live** ({n_live}) |
| `embedded-submission-urls.tsv` | URL + UUID + live/not-live status + sources + github source file |
| `sources/` | Raw collector output + the scripts used |

## Stats
- **Total unique programs (UUIDs):** {len(uuids)}
- **Live embedded forms:** {n_live}
- **Not live (disabled/retired):** {n_not}
- **Unresolved:** {n_unres}
- **By source:** {json.dumps(by_src)}

## How it was collected (multi-source OSINT)
1. **Wayback Machine CDX** — every archived `hackerone.com/*/embedded_submissions/*` capture
   (`http://web.archive.org/cdx/search/cdx?url=hackerone.com&matchType=domain&filter=original:.*embedded_submissions.*`).
2. **GitHub code search (authenticated)** — every public repo referencing `embedded_submissions`
   (security.txt, security-template forks, disclosure pages); raw file content fetched and parsed.
3. **Search-engine dorks** — `"hackerone.com" "embedded_submissions/new"` and security.txt variants.
4. **Live/not-live resolution** — each UUID fetched at `/embedded_submissions/new`; a
   `Program not live` title = retired, the JS form shell = live.

## Notes / ethics
- These URLs are **public** and are the *intended* place to submit reports; the corpus is a
  research/recon index, not a list of vulnerabilities.
- Program UUIDs rotate/retire; re-run `sources/resolve_status.py` to refresh the live column.
- Only submit real, in-scope findings through these forms.
"""
open(f"{BASE}/README.md", "w").write(readme)
print(f"total={len(uuids)} live={n_live} not_live={n_not} unresolved={n_unres} by_src={by_src}")
