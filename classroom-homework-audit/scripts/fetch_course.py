#!/usr/bin/env python3
"""Trage cursul, rosterul, assignment-urile și submisiile din Classroom.

Exemplu:
  python3 fetch_course.py --course-id <COURSE_ID> --out ./audit/data \
      --account <classroom-account>

Scrie: course.json, students.json, coursework.json, submissions_<cwId>.json, attachments.json
Emailurile NU sunt incluse aici (vezi resolve_emails.py).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ccomposio

BASE = "https://classroom.googleapis.com/v1"


def get_all(url, account, key):
    items, token = [], None
    while True:
        u = url + (f"&pageToken={token}" if token else "")
        d = ccomposio.proxy(u, "google_classroom", account)
        if "__error__" in d or d.get("error"):
            raise SystemExit(f"API error: {str(d)[:300]}")
        items += d.get(key, [])
        token = d.get("nextPageToken")
        if not token:
            return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--course-id", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--account", required=True,
                    help="selectorul conexiunii Classroom (composio connections list --toolkit google_classroom)")
    a = ap.parse_args()

    os.makedirs(a.out, exist_ok=True)
    cid = a.course_id

    course = ccomposio.proxy(f"{BASE}/courses/{cid}", "google_classroom", a.account)
    json.dump(course, open(f"{a.out}/course.json", "w"), indent=1, ensure_ascii=False)

    students = get_all(f"{BASE}/courses/{cid}/students?pageSize=200", a.account, "students")
    json.dump({"students": students}, open(f"{a.out}/students.json", "w"), indent=1, ensure_ascii=False)

    cw = get_all(f"{BASE}/courses/{cid}/courseWork?pageSize=100", a.account, "courseWork")
    json.dump({"courseWork": cw}, open(f"{a.out}/coursework.json", "w"), indent=1, ensure_ascii=False)

    attachments = {}
    for item in cw:
        wid = item["id"]
        subs = get_all(f"{BASE}/courses/{cid}/courseWork/{wid}/studentSubmissions?pageSize=200",
                       a.account, "studentSubmissions")
        json.dump({"studentSubmissions": subs}, open(f"{a.out}/submissions_{wid}.json", "w"),
                  indent=1, ensure_ascii=False)
        for s in subs:
            for att in (s.get("assignmentSubmission", {}) or {}).get("attachments", []) or []:
                df = att.get("driveFile")
                if df:
                    attachments[df["id"]] = {"title": df.get("title"), "userId": s.get("userId"),
                                             "courseWorkId": wid, "alternateLink": df.get("alternateLink")}
                elif att.get("link"):
                    attachments.setdefault("_links", []).append(
                        {"url": att["link"].get("url"), "title": att["link"].get("title"),
                         "userId": s.get("userId"), "courseWorkId": wid})
                else:
                    kind = [k for k in att if k not in ("driveFile", "link")]
                    attachments.setdefault("_nonfile", []).append(
                        {"userId": s.get("userId"), "courseWorkId": wid, "kind": kind})
        print(f"  {item.get('title','?')[:45]:45} subs={len(subs)}", flush=True)

    json.dump(attachments, open(f"{a.out}/attachments.json", "w"), indent=1, ensure_ascii=False)
    n_links = len(attachments.get("_links", []))
    with_email = sum(1 for s in students if (s.get("profile") or {}).get("emailAddress"))
    print(f"\ncourse={course.get('name')} students={len(students)} coursework={len(cw)} "
          f"driveFiles={len([k for k in attachments if not k.startswith('_')])} "
          f"linkuri={n_links} cu_email={with_email}")
    if not with_email:
        print("ATENTIE: rosterul nu are emailAddress -> rulează resolve_emails.py (scope lipsă)")


if __name__ == "__main__":
    main()
