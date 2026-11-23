#!/usr/bin/env python3
"""Clonează repo-urile GitHub din attachments și calculează metrici de cadentă.

  python3 repo_metrics.py --attachments data/attachments.json --out data/repos.json --dir ./repos

Metrici per repo: commits, zile active, gap median/max (zile), săptămâni active,
zile de la ultimul commit, branches, autori non-umani (codex/claude/bot).
"""
import argparse
import json
import os
import re
import statistics
import subprocess
from datetime import datetime, timezone

GH = re.compile(r"github\.com[/:]([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:[/?#]|$)")


def repos_from_attachments(att):
    out = {}
    for link in att.get("_links", []) or []:
        m = GH.search(str(link.get("url") or ""))
        if m:
            slug = f"{m.group(1)}/{m.group(2)}"
            out.setdefault(slug, {"userId": link.get("userId"),
                                  "courseWorkId": link.get("courseWorkId")})
    for fid, meta in att.items():
        if fid.startswith("_"):
            continue
        for field in ("alternateLink", "title", "url"):
            m = GH.search(str(meta.get(field) or ""))
            if m:
                slug = f"{m.group(1)}/{m.group(2)}"
                out[slug] = {"userId": meta.get("userId"), "courseWorkId": meta.get("courseWorkId")}
                break
    return out


def measure(path, now):
    g = lambda *a: subprocess.run(["git", "-C", path, *a], capture_output=True, text=True).stdout.strip()
    raw = g("log", "--pretty=%H|%an|%ae|%aI")
    rows = [r.split("|") for r in raw.splitlines() if r.count("|") == 3]
    if not rows:
        return None
    dates = sorted(datetime.fromisoformat(r[3]).astimezone(timezone.utc) for r in rows)
    gaps = [(b - a).days for a, b in zip(dates, dates[1:])]
    weeks = len({d.isocalendar()[:2] for d in dates})
    bots = sum(1 for r in rows if re.search(r"(codex|claude|copilot|bot)@", r[2], re.I))
    return {
        "commits": len(rows),
        "active_days": len({d.date() for d in dates}),
        "first": dates[0].date().isoformat(),
        "last": dates[-1].date().isoformat(),
        "last_age_days": (now - dates[-1]).days,
        "max_gap_days": max(gaps) if gaps else 0,
        "median_gap_days": round(statistics.median(gaps), 1) if gaps else 0,
        "active_weeks": weeks,
        "branches": len([b for b in g("branch", "-a").splitlines() if b.strip()]),
        "bot_commits": bots,
        "weekly_rhythm": (max(gaps) <= 7) if gaps else False,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--attachments", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dir", default="./repos")
    a = ap.parse_args()

    now = datetime.now(timezone.utc)
    os.makedirs(a.dir, exist_ok=True)
    repos = repos_from_attachments(json.load(open(a.attachments)))
    out = {}
    for slug, meta in sorted(repos.items()):
        dest = os.path.join(a.dir, slug.replace("/", "__"))
        if not os.path.isdir(os.path.join(dest, ".git")):
            if os.path.isdir(dest):
                subprocess.run(["rm", "-rf", dest])
            p = subprocess.run(["git", "clone", "--quiet", "--bare",
                                f"https://github.com/{slug}.git", dest],
                               capture_output=True, text=True)
            if p.returncode != 0:
                out[slug] = {**meta, "error": "clone_failed",
                             "detail": (p.stderr or "").strip()[:160]}
                print(f"FAIL {slug}: {out[slug]['detail'][:80]}")
                continue
        m = measure(dest, now)
        out[slug] = {**meta, **(m or {"error": "no_commits"})}
        if m:
            print(f"{slug:50} commits={m['commits']:3} gap_max={m['max_gap_days']:3} "
                  f"weeks={m['active_weeks']:2} last={m['last']}")
    json.dump(out, open(a.out, "w"), indent=1, ensure_ascii=False)
    print(f"\n{len(out)} repo-uri; fără acces: {[k for k,v in out.items() if v.get('error')]}")


if __name__ == "__main__":
    main()
