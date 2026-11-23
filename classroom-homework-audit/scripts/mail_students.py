#!/usr/bin/env python3
"""Trimite emailuri personalizate per student, din adresa profesorului, prin Gmail API.

  # 1. previzualizare (nu trimite nimic)
  python3 mail_students.py --students data/students.json --emails data/emails.json \
      --evidence data/evidence.json --from prof@universitate.ro --account gmail_tal-fury --dry-run

  # 2. UN singur test către propria adresă
  python3 mail_students.py ... --test prof@gmail.com

  # 3. lotul, doar după confirmarea testului
  python3 mail_students.py ... --send

Structura minimă per student în --evidence (restul e opțional și se omite curat):
  {"done": 6, "tasks": {"Python recap": "nepredat"}, "repo": "owner/name",
   "cad": {"commits": 5, "last": "2026-11-14", "max_gap_days": 19, "last_age_days": 8},
   "archives": "Week02.zip, Week03.zip", "verdicts": {"W2": "no"}, "labs": ["..."]}
"""
import argparse
import base64
import json
import os
import sys
import time
from datetime import date
from email.message import EmailMessage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ccomposio

RO_MONTHS = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie",
             "august", "septembrie", "octombrie", "noiembrie", "decembrie"]
DISCLAIMER = "Atentie: acest email a fost generat cu AI, s-ar putea sa fie desincronizari."
RECO = ("Recomandare: pune tot ce ai lucrat (cod, notebook-uri, un README cu ce ai rulat) "
        "într-un repository public pe GitHub. Îți dă istoric de commit-uri, arată progresul "
        "săptămânal și e mult mai ușor de verificat și de continuat.")
SYM = {"no": "nefăcut", "partial": "parțial", "yes": "ok"}


def first_name(full):
    first = tc(full).split()[0] if full else ""
    parts = [p for p in first.split("-") if len(p) > 1] or [first]
    return "-".join(parts)


def tc(name):
    out = []
    for tok in name.replace("---", "-").replace("--", "-").split():
        parts = [p.capitalize() for p in tok.split("-") if p]
        if len(parts) > 2:
            parts = [p for p in parts if len(p) > 1]
        out.append("-".join(parts))
    return " ".join(out)


def render(name, ev, sender, date_str, report_url=""):
    first = first_name(tc(name))
    tasks = ev.get("tasks") or {}
    lines = "\n".join(f"  - {k}: {v}" for k, v in tasks.items())
    done = ev.get("done")
    head = f"Teme predate: {done}/8" if done is not None else "Situația temelor"

    cad = ev.get("cad") or {}
    if ev.get("repo") and cad.get("commits"):
        gap = cad.get("max_gap_days")
        verdict = ("ritm săptămânal respectat" if gap is not None and gap <= 7
                   else "aproape de ritmul săptămânal" if gap is not None and gap <= 14
                   else "pauze mari între commit-uri")
        repo_block = (f"Repository: {ev['repo']}\n"
                      f"  - {cad['commits']} commit-uri, ultimul pe {cad.get('last','?')}\n"
                      f"  - cea mai lungă pauză între commit-uri: {gap} zile ({verdict})")
    elif ev.get("repo"):
        repo_block = (f"Repository: {ev['repo']} — nu îl pot accesa (probabil e privat sau gol). "
                      "Fă-l public și îmi verific temele direct din el, cu istoric de commit-uri.")
    elif ev.get("archives"):
        repo_block = (f"Nu ai un repository GitHub — ai trimis arhive: {ev['archives']}. "
                      "Le-am verificat direct, deci nu există istoric de commit-uri.\n" + RECO)
    else:
        repo_block = ("Nu am găsit nici repository, nici arhivă cu cod pentru temele InstaKill — "
                      "dacă ai predat altfel, răspunde la acest email.")

    todo = []
    for w, v in (ev.get("verdicts") or {}).items():
        if v != "yes":
            todo.append(f"{w} în cod: {SYM.get(v, v)}")
    todo += ev.get("labs") or []
    todo += ev.get("notes") or []
    todo = list(dict.fromkeys(todo))[:9]
    todo_txt = "\n".join(f"  - {t}" for t in todo) or "  - nimic de semnalat, ești la zi"

    report_block = f"Raport complet: {report_url}\n" if report_url else ""
    subject = f"Situatia temelor la materia {ev.get('course', 'Programming for AI')} — {tc(name)}"
    text = f"""Bună, {first},

Mai jos ai situația temelor la {ev.get('course', 'Programming for AI')}, așa cum reiese din Google Classroom și din materialul predat (repository sau arhivă), verificată la {date_str}.

{head}
{lines}

{repo_block}

De completat / de verificat:
{todo_txt}

Dacă ceva nu se potrivește cu situația ta, răspunde la acest email și corectăm.
{report_block}
—
{DISCLAIMER}

{sender}
"""
    return subject, text


def send(from_name, from_addr, to, subject, text, account):
    msg = EmailMessage()
    msg["From"] = f"{from_name} <{from_addr}>"
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text, subtype="plain", charset="utf-8")
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    d = ccomposio.proxy("https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
                        "gmail", account, method="POST",
                        data={"raw": raw}, headers=("content-type: application/json",))
    return {"ok": bool(d.get("id")), "id": d.get("id"), "raw": None if d.get("id") else str(d)[:200]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--students", required=True)
    ap.add_argument("--emails", required=True)
    ap.add_argument("--evidence")
    ap.add_argument("--from", dest="sender_email", required=True)
    ap.add_argument("--from-name", default="")
    ap.add_argument("--account", required=True, help="selector conexiune gmail (ex. gmail_tal-fury)")
    ap.add_argument("--date", default="")
    ap.add_argument("--report-url", default="", help="link opțional către raport, dacă îl pui undeva accesibil")
    ap.add_argument("--only", default="", help="trimite doar la acest nume")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--test", default="", help="trimite UN mail de test la această adresă")
    ap.add_argument("--send", action="store_true")
    a = ap.parse_args()

    if not (a.dry_run or a.test or a.send):
        raise SystemExit("Alege un mod: --dry-run (previzualizare), --test <adresa> sau --send.")
    students = json.load(open(a.students))["students"]
    emails = {tc(k): v for k, v in json.load(open(a.emails)).items()}
    evidence = json.load(open(a.evidence)) if a.evidence else {}
    sender_name = a.from_name or a.sender_email.split("@")[0].replace(".", " ").title()
    today = date.today()
    date_str = a.date or f"{today.day} {RO_MONTHS[today.month - 1]} {today.year}"

    # identitatea expeditorului - obligatoriu înainte de trimitere
    me = ccomposio.proxy("https://gmail.googleapis.com/gmail/v1/users/me/profile", "gmail", a.account)
    actual = (me or {}).get("emailAddress")
    if actual and actual.lower() != a.sender_email.lower():
        raise SystemExit(f"Conexiunea {a.account} trimite din {actual}, nu din {a.sender_email}. "
                         "Linkează contul corect.")
    if not actual:
        raise SystemExit(f"Nu pot citi profilul Gmail pentru {a.account}: {str(me)[:200]}")

    names = [tc((s.get("profile") or {}).get("name", {}).get("fullName", "")) for s in students]
    if a.only:
        names = [n for n in names if n == a.only]

    sent = 0
    for name in names:
        addr = (emails.get(tc(name)) or {})
        addr = addr.get("email") if isinstance(addr, dict) else addr
        if not addr:
            print("SKIP (fără email)", name)
            continue
        subject, text = render(tc(name), evidence.get(tc(name), {}), sender_name, date_str,
                               a.report_url)
        if a.dry_run:
            print("=" * 70, f"\n{addr}\n{subject}\n")
            print(text)
            continue
        if a.test:
            r = send(sender_name, a.sender_email, a.test, "[TEST] " + subject,
                     "[EMAIL DE TEST — nu a fost trimis niciunui student]\n\n" + text, a.account)
            print(json.dumps(r, ensure_ascii=False))
            return
        r = send(sender_name, a.sender_email, addr, subject, text, a.account)
        print(("ok  " if r["ok"] else "FAIL"), name, addr, r.get("id") or r.get("raw"))
        sent += bool(r["ok"])
        time.sleep(2)
    if not a.dry_run and not a.test:
        print(f"\ntrimise {sent}/{len(names)}")


if __name__ == "__main__":
    main()
