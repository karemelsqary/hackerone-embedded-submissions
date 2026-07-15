# HackerOne Embedded-Submission Form URLs

A collected, de-duplicated corpus of **HackerOne embedded-submission form URLs** — the
`https://hackerone.com/<UUID>/embedded_submissions/new` links that organisations put in their
`/.well-known/security.txt`, `/security` pages, and vulnerability-disclosure pages so anyone can
report a bug to their program **without a HackerOne account**. The `<UUID>` is the program's
embedded-submission identifier.

_Collected 2026-07-15. Public data only (archives + public repos + search indexes)._

## Files
| File | What |
|---|---|
| `embedded-submission-urls.txt` | **Master list** — every unique embedded-submission URL (390) |
| `embedded-submission-urls-LIVE.txt` | Only the forms currently **live** (284) |
| `embedded-submission-urls.tsv` | URL + UUID + live/not-live status + sources + github source file |
| `sources/` | Raw collector output + the scripts used |

## Stats
- **Total unique programs (UUIDs):** 390
- **Live embedded forms:** 284
- **Not live (disabled/retired):** 105
- **Unresolved:** 1
- **By source:** {"github": 215, "wayback": 377}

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
