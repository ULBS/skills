#!/usr/bin/env python3
"""Descarcă fișierele predate (arhive, notebook-uri) prin proxy-ul Drive al Composio.

  python3 download_drive_files.py --attachments data/attachments.json --out ./drive \
      --account googledrive_minify-alley --ext .zip,.rar,.7z,.ipynb

Proxy-ul întoarce JSON cu binary_data.url (R2 semnat). Fișierele > ~250 MB sunt refuzate
de proxy -> marcate not_downloaded, fără să întrerupă restul lotului.
"""
import argparse
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ccomposio


def fetch(url, dest):
    with urllib.request.urlopen(urllib.request.Request(url), timeout=600) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    return os.path.getsize(dest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--attachments", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--account", required=True,
                    help="selectorul conexiunii Drive (composio connections list --toolkit googledrive)")
    ap.add_argument("--ext", default=".zip,.rar,.7z,.tar.gz,.ipynb")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()

    exts = tuple(e.strip().lower() for e in a.ext.split(","))
    att = json.load(open(a.attachments))
    os.makedirs(a.out, exist_ok=True)
    ok, fail = [], []
    n = 0
    for fid, meta in att.items():
        if fid.startswith("_"):
            continue
        title = meta.get("title") or ""
        if not title.lower().endswith(exts):
            continue
        if a.limit and n >= a.limit:
            break
        dest = os.path.join(a.out, title.replace("/", "-"))
        if os.path.exists(dest) and os.path.getsize(dest) > 1000:
            ok.append((title, os.path.getsize(dest)))
            continue
        n += 1
        d = ccomposio.proxy(f"https://www.googleapis.com/drive/v3/files/{fid}?alt=media",
                            "googledrive", a.account, timeout=600)
        bd = (d or {}).get("binary_data")
        if not bd or not bd.get("url"):
            reason = str(d)[:120]
            print(f"FAIL {title[:50]:50} {reason}")
            fail.append({"file": title, "userId": meta.get("userId"), "reason": "not_downloaded",
                         "detail": reason})
            continue
        try:
            size = fetch(bd["url"], dest)
            print(f"ok   {title[:50]:50} {size/1024/1024:7.1f} MB")
            ok.append((title, size))
        except Exception as e:
            print(f"FAIL {title[:50]:50} {type(e).__name__}")
            fail.append({"file": title, "userId": meta.get("userId"), "reason": "download_error",
                         "detail": str(e)[:120]})

    json.dump({"ok": ok, "fail": fail},
              open(os.path.join(a.out, "_download_report.json"), "w"), indent=1, ensure_ascii=False)
    print(f"\n{len(ok)} descărcate, {len(fail)} eșuate, "
          f"{sum(s for _, s in ok)/1024/1024:.1f} MB")


if __name__ == "__main__":
    main()
