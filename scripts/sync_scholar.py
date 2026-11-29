#!/usr/bin/env python3
"""Sync the publication list from Google Scholar into _data/scholar.json.

Settings live under `scholar:` in _config.yml. Entries in _data/publications.yml
with a matching title enrich the synced data (DOI link, code, topic).

If Scholar cannot be reached or returns a block page, the existing data file is
left untouched so the site keeps working.

Usage: python3 scripts/sync_scholar.py
"""
import html
import json
import re
import sys
import time
import urllib.request
from datetime import date
from http.cookiejar import CookieJar
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_data" / "scholar.json"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
PAGE = 100


def warn(msg):
    # Rendered as an annotation in GitHub Actions, plain text locally.
    print(f"::warning::{msg}")


def norm(title):
    return re.sub(r"[^a-z0-9]", "", html.unescape(title).lower())


def text(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def fetch(opener, url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
            with opener.open(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # network errors, 429, 5xx
            if i == tries - 1:
                raise
            print(f"retry {i + 1}: {e}")
            time.sleep(10 * (i + 1))


def parse_rows(page):
    pubs = []
    for row in re.findall(r'<tr class="gsc_a_tr">(.*?)</tr>', page, re.S):
        link = re.search(r'<a href="([^"]+)" class="gsc_a_at">(.*?)</a>', row, re.S)
        if not link:
            continue
        gray = re.findall(r'<div class="gs_gray">(.*?)</div>', row, re.S)
        venue = re.sub(r'<span class="gs_oph">.*?</span>', "", gray[1] if len(gray) > 1 else "", flags=re.S)
        cites = re.search(r'class="gsc_a_ac gs_ibl">(\d*)<', row)
        year = re.search(r'class="gsc_a_h gsc_a_hc gs_ibl">(\d{4})<', row)
        pubs.append({
            "title": text(link.group(2)),
            "authors": text(gray[0]) if gray else "",
            "venue": text(venue),
            "year": int(year.group(1)) if year else None,
            "citations": int(cites.group(1)) if cites and cites.group(1) else 0,
            "scholar_url": "https://scholar.google.com" + html.unescape(link.group(1)),
        })
    return pubs


def parse_stats(page):
    cells = [int(x) for x in re.findall(r'<td class="gsc_rsb_std">(\d+)</td>', page)]
    if len(cells) >= 6:
        return {"citations": cells[0], "h_index": cells[2], "i10_index": cells[4]}
    return None


def main():
    config = yaml.safe_load((ROOT / "_config.yml").read_text(encoding="utf-8"))["scholar"]
    user = config["user"]
    me = config.get("me", [])
    exclude = [norm(t) for t in config.get("exclude") or []]
    topics = config.get("topics") or {}
    default_topic = config.get("default_topic", "other")
    manual = {norm(p["title"]): p for p in yaml.safe_load((ROOT / "_data" / "publications.yml").read_text(encoding="utf-8")) or []}

    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
    base = f"https://scholar.google.com/citations?user={user}&hl=en&sortby=pubdate&pagesize={PAGE}"
    pubs, stats, start = [], None, 0
    try:
        while True:
            page = fetch(opener, f"{base}&cstart={start}")
            rows = parse_rows(page)
            stats = stats or parse_stats(page)
            pubs += rows
            if len(rows) < PAGE:
                break
            start += PAGE
            time.sleep(5)
    except Exception as e:
        warn(f"Could not fetch Google Scholar ({e}); keeping existing data.")
        return 0

    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    if not pubs or not stats:
        warn("Google Scholar returned no publications (blocked or layout changed); keeping existing data.")
        return 0
    if len(pubs) < 0.5 * len(old.get("publications", [])):
        warn(f"Only {len(pubs)} publications parsed (previously {len(old['publications'])}); keeping existing data.")
        return 0

    out = []
    for p in pubs:
        key = norm(p["title"])
        if any(x and x in key for x in exclude):
            continue
        # Long author lists are truncated by Scholar; make sure the owner is shown.
        if me and not any(m in p["authors"] for m in me) and p["authors"].endswith("..."):
            p["authors"] = p["authors"][:-3].rstrip(", ") + ", ..., " + me[0]
        arxiv = re.search(r"arxiv[^\d]*(\d{4}\.\d{4,5})", p["venue"], re.I)
        p["preprint"] = bool(arxiv) or "preprint" in p["venue"].lower()
        p["url"] = f"https://arxiv.org/abs/{arxiv.group(1)}" if arxiv else p["scholar_url"]
        haystack = (p["title"] + " " + p["venue"]).lower()
        p["topic"] = next((t for t, words in topics.items() if any(w in haystack for w in words)), default_topic)
        m = manual.get(key)
        if m:  # hand-curated metadata wins
            for field in ("url", "code", "topic"):
                if m.get(field):
                    p[field] = m[field]
        out.append(p)

    data = {
        "profile": f"https://scholar.google.com/citations?user={user}",
        "stats": stats,
        "publications": out,
    }
    if {k: old.get(k) for k in data} == data:
        print(f"No changes ({len(out)} publications).")
        return 0
    data["updated"] = date.today().isoformat()
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(out)} publications, {stats['citations']} citations.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
