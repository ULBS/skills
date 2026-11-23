---
name: classroom-homework-audit
description: "Audit Classroom homework, repos, archives, student emails."
version: 2.0.0
author: canti
license: MIT
metadata:
  hermes:
    tags: [classroom, grading, google-classroom, composio, reports, email]
    related_skills: [google-classroom-ops, google-workspace, gmail-document-retrieval]
---

# Classroom homework audit

Audit complet al unui curs Google Classroom: cine a predat ce, ce conține efectiv codul,
ritmul de lucru din commit-uri, apoi raport HTML și email personalizat per student.

## When to Use

Încarcă skill-ul când utilizatorul cere să:

- verifice / evalueze temele studenților unui curs Google Classroom
- vadă cine a predat și cine nu, cu dovezi din cod (repo, arhive, notebook-uri)
- genereze un raport public cu situația temelor
- trimită emailuri personalizate studenților pe baza situației temelor
- obțină adresele de email ale studenților din Classroom

Nu îl folosi pentru a crea teme, a pune note în Classroom sau pentru cursuri non-Classroom.

## Ordinea de lucru

```
0. prerequisite (o singură dată)   -> references/setup-scopes.md
1. date din Classroom              -> fetch_course.py
2. emailuri                        -> resolve_emails.py
3. dovezi: repo / arhive / notebook-> repo_metrics.py + download_drive_files.py
4. audit funcțional               -> criterii derivate din descrierea temei
5. raport HTML                     -> publicare prin Caddy
6. emailuri către studenți         -> mail_students.py (dry-run -> test -> lot)
```

Lucrează într-un singur director de audit, ex. `./audit/`, cu subdirectoare `data/ drive/ repos/`.
Toate scripturile scriu JSON în `--out` și nu ating nimic din Classroom.

---

## Faza 0 — prerequisite

Citește `references/setup-scopes.md` **înainte** de primul apel. Pe scurt, trebuie să existe:

| Ce | De ce | Cum verifici |
|---|---|---|
| Classroom connection cu `classroom.profile.emails` | altfel rosterul nu are `emailAddress` | `GET /v1/userProfiles/me` conține `emailAddress` |
| Gmail connection pe adresa profesorului | Classroom/Drive nu au scope de Gmail | `GET /gmail/v1/users/me/profile` → `emailAddress` = profesorul |
| Drive connection pe același cont | descărcarea arhivelor/notebook-urilor | `GET /drive/v3/about?fields=user` |

Dacă unul lipsește, oprește-te și rezolvă-l: nu există workaround care să producă date corecte.

## Faza 1 — datele cursului

```bash
python3 scripts/fetch_course.py --course-id <COURSE_ID> --out ./audit/data \
  --account <classroom-account>
```

Scrie `course.json`, `students.json`, `coursework.json`, `submissions_<courseWorkId>.json`,
`attachments.json`. La final afișează numărul de studenți, teme, fișiere Drive, linkuri și
câți studenți au deja `emailAddress`.

`attachments.json` are trei feluri de chei:

- `<fileId>` → fișiere Drive (arhive, notebook-uri)
- `_links` → atașamente de tip link — **aici apar repo-urile GitHub**
- `_nonfile` → YouTube / forms, fără dovezi

**Verifică:** numărul de studenți e cel așteptat, fiecare temă are fișier de submisii, iar
`attachments.json` conține atât fișiere, cât și linkuri. Un student fără nicio atașare nu are dovezi —
spune asta, nu presupune.

## Faza 2 — emailurile studenților (doar API)

```bash
python3 scripts/resolve_emails.py --course-id <COURSE_ID> --account <classroom-account> \
  --out ./audit/data/emails.json
```

Ia `profile.emailAddress` direct din roster, într-un singur apel. Scriptul:

- verifică mai întâi `userProfiles/me`; dacă lipsește `emailAddress`, se oprește cu instrucțiunea
  exactă (scope-ul nu e în token — vezi `references/setup-scopes.md`), nu încearcă ghiceli;
- raportează câți studenți au email și refuză să scrie un fișier incomplet fără `--allow-missing`;
- scrie `{nume: {email, userId}}`.

Nu se ghicește niciodată o adresă din tipar de nume: o adresă greșită înseamnă un email trimis
altcuiva.

## Faza 3 — dovezi: repo-uri, arhive, notebook-uri

```bash
python3 scripts/repo_metrics.py --attachments ./audit/data/attachments.json \
  --out ./audit/data/repos.json --dir ./audit/repos
```

Per repo: commits, zile active, gap maxim/median între commit-uri, săptămâni active, zile de la
ultimul commit, branches, commits ale tool-urilor (`codex@localhost` etc.). Repo inexistent/privat
se raportează ca `clone_failed` — nu ca „nu a predat".

Convenția pentru „un commit pe săptămână": **gap maxim ≤ 7 zile**, dar raportează mereu și gap-ul
median și săptămânile active — un singur număr ascunde push-ul unic de la final.

```bash
python3 scripts/download_drive_files.py --attachments ./audit/data/attachments.json \
  --out ./audit/drive --account <drive-account> --ext .zip,.rar,.7z,.ipynb
```

- proxy-ul Drive întoarce JSON: descarcă de la `binary_data.url`;
- fișierele peste ~250 MB sunt refuzate → marcate `not_downloaded` în `_download_report.json`;
- dezarhivează cu `7z x`; la `.rar` codul de ieșire poate fi `2` deși a extras — numără fișierele;
- verdict notebook: are output executat? ultimul heading `RESULTS` e completat? (caută ultimul
  heading, nu cuvântul din instrucțiuni).

## Faza 4 — audit funcțional

Singura dovadă e codul predat. Pentru fiecare temă, citește descrierea din `coursework.json`,
derivă 3–8 criterii verificabile și caută artefacte concrete:

| tip de temă | criterii tipice |
|---|---|
| modul / serviciu | clasa cerută, funcțiile din contract, document de contract cu request/201/erori |
| endpoint HTTP | rută, parametri de query, paginare, cosine + tie-break, filtre |
| artefacte de date | fișier `.npz`, model încărcat și folosit efectiv |
| evaluare | script de evaluare, metrică, raport, protocol descris |

Verdict per temă: `yes` / `partial` / `no` + o notă de o linie cu ce lipsește. O rută prezentă fără
comportamentul cerut e `partial`, nu `yes`. O arhivă cu alt proiect decât tema e „fără dovezi"
pentru tema respectivă — spune-o explicit.

## Faza 5 — raport

HTML self-contained (CSS/JS inline, fără CDN). Secțiuni: roster + stare submisii, cadentă
commit-uri, inventar repo-uri, verdicte funcționale, laboratoare, „fără nimic de verificat",
metodă. Marchează explicit studenții care **au predat arhive, nu repo** — e alt tip de dovadă.

Publicare prin Caddy (`~/infra/caddy/Caddyfile`, root static `~/reports`), apoi **restart** la
container: un bind-mount pe fișier nu vede inode-ul nou la reload.

```bash
docker restart caddy-proxy && curl -sI https://<apex>/<path> | head -3
```

## Faza 6 — emailuri către studenți

```bash
# 1. previzualizare
python3 scripts/mail_students.py --students ./audit/data/students.json \
  --emails ./audit/data/emails.json --evidence ./audit/data/evidence.json \
  --from prof@universitate.ro --from-name "Prenume Nume" --account <gmail-account> \
  --report-url https://<apex>/<path> --dry-run

# 2. UN test către propria adresă, apoi confirmare umană
python3 scripts/mail_students.py ... --test prof@gmail.com

# 3. lotul
python3 scripts/mail_students.py ... --send
```

Scriptul verifică întâi identitatea conexiunii Gmail și refuză să trimită dacă nu coincide cu `--from`.

Reguli de conținut: persoana a 2-a singular; ce a predat și ce lipsește, pe teme; bloc de repo cu
commit-uri și pauza maximă — sau linia explicită „ai trimis arhive, nu repo" urmată de recomandarea
de a pune totul într-un repo public; listă scurtă de recuperat; disclaimer
*„Atentie: acest email a fost generat cu AI, s-ar putea sa fie desincronizari."*; semnătură doar numele.

**Verifică după trimitere:** `in:sent` = studenți + 1 test, `To` unic, `From` = profesor,
0 bounce (`from:mailer-daemon`), SPF/DKIM pass pe test.

## Checklist final

- [ ] numărul de studenți = cel din Classroom; toți au email din API
- [ ] fiecare temă are fișier de submisii
- [ ] repo-uri clonate; cele inaccesibile listate separat
- [ ] verdicte pentru fiecare temă predată
- [ ] raportul întoarce 200
- [ ] test primit înainte de lot
- [ ] lot: trimise = destinatari, fără bounce

## Referințe

- `references/setup-scopes.md` — configurarea scope-urilor și a conexiunilor (obligatoriu la început)
- `references/pitfalls.md` — capcanele care costă timp

## Scripturi

| script | rol | dependințe |
|---|---|---|
| `scripts/ccomposio.py` | wrapper CLI: `proxy()` REST + `dev_exec()` pentru dev project | CLI `composio` |
| `scripts/fetch_course.py` | curs, roster, teme, submisii, atașamente | classroom connection |
| `scripts/resolve_emails.py` | emailuri din `profile.emailAddress`, cu preflight pe scope | scope `classroom.profile.emails` |
| `scripts/repo_metrics.py` | clone + metrici de cadentă | `git`, acces la repo |
| `scripts/download_drive_files.py` | arhive / notebook-uri prin `binary_data.url` | drive connection, `7z` |
| `scripts/mail_students.py` | previzualizare / test / lot, cu verificarea expeditorului | gmail connection |

Toate folosesc `TERM=dumb NO_COLOR=1 CI=1` intern, deci nu depind de TUI.
Niciun script nu scrie în Classroom: doar citesc și scriu fișiere locale.
