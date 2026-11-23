#!/usr/bin/env python3
"""Emailurile studenților, direct din Classroom API (profile.emailAddress).

  python3 resolve_emails.py --course-id 123456789 --account google_classroom_superb-lorien \
      --out ./audit/data/emails.json

Preflight: verifică `userProfiles/me`. Dacă tokenul nu are scope-ul `classroom.profile.emails`,
scriptul se oprește cu instrucțiunea de remediere (references/setup-scopes.md) — nu ghicește
adrese din tipare de nume.

Opțional, când conexiunea cu scope trăiește într-un Composio dev project:
  --dev-cwd <dir cu .composio> --dev-user-id pg-test-...
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ccomposio

BASE = "https://classroom.googleapis.com/v1"
EXIT_NO_SCOPE = 2
EXIT_MISSING = 3


def tcname(name):
    out = []
    for tok in (name or "").replace("---", "-").replace("--", "-").split():
        parts = [p.capitalize() for p in tok.split("-") if p]
        if len(parts) > 2:
            parts = [p for p in parts if len(p) > 1]
        out.append("-".join(parts))
    return " ".join(out)


class Client:
    """Două transporturi: proxy REST (normal) sau playground-execute (dev project)."""

    def __init__(self, account, dev_cwd=None, dev_user_id=None):
        self.account = account
        self.dev = (dev_cwd, dev_user_id) if (dev_cwd and dev_user_id) else None

    def me(self):
        if self.dev:
            return ccomposio.dev_exec("GOOGLE_CLASSROOM_USER_PROFILES_GET",
                                      {"userId": "me"}, self.dev[1], self.dev[0])
        return ccomposio.proxy(f"{BASE}/userProfiles/me", "google_classroom", self.account)

    def students(self, course_id):
        if self.dev:
            d = ccomposio.dev_exec("GOOGLE_CLASSROOM_COURSES_STUDENTS_LIST",
                                   {"courseId": course_id, "pageSize": 100},
                                   self.dev[1], self.dev[0])
            return (d or {}).get("students", [])
        out, token = [], None
        while True:
            url = f"{BASE}/courses/{course_id}/students?pageSize=200" + (f"&pageToken={token}" if token else "")
            d = ccomposio.proxy(url, "google_classroom", self.account)
            if d.get("error") or "__error__" in d:
                raise SystemExit(f"Classroom API: {str(d)[:300]}")
            out += d.get("students", [])
            token = d.get("nextPageToken")
            if not token:
                return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--course-id", required=True)
    ap.add_argument("--account",
                    help="selectorul conexiunii Classroom (nu e necesar cu --dev-cwd/--dev-user-id)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--allow-missing", action="store_true",
                    help="scrie și dacă unii studenți nu au email (altfel ieși cu cod 3)")
    ap.add_argument("--dev-cwd")
    ap.add_argument("--dev-user-id")
    a = ap.parse_args()

    if not (a.dev_cwd and a.dev_user_id) and not a.account:
        raise SystemExit("Dă --account <selector Classroom> (sau transportul dev: --dev-cwd + --dev-user-id).")
    c = Client(a.account, a.dev_cwd, a.dev_user_id)

    me = c.me() or {}
    if not me.get("emailAddress"):
        print("STOP: tokenul nu are scope-ul classroom.profile.emails.\n"
              "  userProfiles/me nu conține emailAddress, deci nici rosterul nu va conține.\n"
              "  Remediază în ordinea din references/setup-scopes.md:\n"
              "   1) Data access în Google Cloud: + classroom.profile.emails\n"
              "   2) scope-ul în auth config-ul Composio (custom, nu managed)\n"
              "   3) reconectare (tokenul vechi nu capătă scope-uri noi)\n"
              f"  Răspuns primit: {str(me)[:200]}", file=sys.stderr)
        return EXIT_NO_SCOPE

    students = c.students(a.course_id)
    if not students:
        print(f"STOP: niciun student în cursul {a.course_id} (verifică ID-ul și contul).",
              file=sys.stderr)
        return 1

    res, missing = {}, []
    for s in students:
        prof = s.get("profile") or {}
        name = tcname((prof.get("name") or {}).get("fullName", ""))
        email = prof.get("emailAddress")
        if name and email:
            res[name] = {"email": email, "userId": s.get("userId")}
        else:
            missing.append(name or s.get("userId"))

    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
    json.dump(res, open(a.out, "w"), indent=1, ensure_ascii=False)

    print(f"emailuri: {len(res)}/{len(students)} studenți → {a.out}")
    if missing:
        print("FĂRĂ EMAIL:", missing, file=sys.stderr)
        if not a.allow_missing:
            print("Nu scriu un lot incomplet. Rulează din nou cu --allow-missing doar dacă "
                  "ai verificat manual studenții lipsă.", file=sys.stderr)
            return EXIT_MISSING
    return 0


if __name__ == "__main__":
    sys.exit(main())
