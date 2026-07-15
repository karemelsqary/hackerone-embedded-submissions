#!/usr/bin/env python3
"""Aggregate all sources into the canonical master list of HackerOne embedded-submission URLs.
Normalizes every hit to https://hackerone.com/<UUID>/embedded_submissions/new (UUID = program id)."""
import re, glob, os, json

BASE = "/home/hunter/new_agent/targets/hackerone-embeded"
SRC = f"{BASE}/sources"
UUID = r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
RE = re.compile(r'hackerone\.com/(' + UUID + r')/embedded_submissions/(new|script)')

# uuid -> {"sources": set, "variants": set}
data = {}
def add(uuid, variant, source):
    uuid = uuid.lower()
    d = data.setdefault(uuid, {"sources": set(), "variants": set()})
    d["sources"].add(source); d["variants"].add(variant)

# Wayback
for wf in ["wayback_embedded.txt", "wayback_embedded2.txt"]:
    p = f"{SRC}/{wf}"
    if os.path.exists(p):
        for line in open(p, errors="replace"):
            for m in RE.finditer(line):
                add(m.group(1), m.group(2), "wayback")

# GitHub raw-harvest tsv (url \t repo::path)
p = f"{SRC}/gh_urls.tsv"
if os.path.exists(p):
    for line in open(p, errors="replace"):
        m = RE.search(line)
        if m:
            attrib = line.strip().split("\t")[-1] if "\t" in line else "github"
            add(m.group(1), m.group(2), "github")

# any extra manually-saved urls
p = f"{SRC}/extra_urls.txt"
if os.path.exists(p):
    for line in open(p, errors="replace"):
        for m in RE.finditer(line):
            add(m.group(1), m.group(2), "websearch")

uuids = sorted(data)
# master list (canonical /new)
with open(f"{BASE}/embedded-submission-urls.txt", "w") as f:
    for u in uuids:
        f.write(f"https://hackerone.com/{u}/embedded_submissions/new\n")
# detailed tsv
with open(f"{BASE}/embedded-submission-urls.tsv", "w") as f:
    f.write("embedded_submission_url\tuuid\tsources\tvariants\n")
    for u in uuids:
        d = data[u]
        f.write(f"https://hackerone.com/{u}/embedded_submissions/new\t{u}\t{','.join(sorted(d['sources']))}\t{','.join(sorted(d['variants']))}\n")

by_src = {}
for u in uuids:
    for s in data[u]["sources"]:
        by_src[s] = by_src.get(s, 0) + 1
print(f"TOTAL unique programs (UUIDs): {len(uuids)}")
print("by source:", json.dumps(by_src))
