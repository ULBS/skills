# Setup de la zero: scope-uri și conexiuni

Trei lucruri trebuie să existe înainte de prima rulare: un **Classroom connection cu scope de
email**, un **Gmail connection pe adresa profesorului** și un **Drive connection** pe același cont.
Fără ele, API-ul nu dă eroare — pur și simplu **omite câmpuri**, iar auditul produce date false.

Timp: ~10 minute, o singură dată per instalare.

---

## 1. Activează Classroom API

`https://console.cloud.google.com/apis/library/classroom.googleapis.com` → **Enable**
(în proiectul în care creezi OAuth client-ul).

Semn că nu e activat: răspuns `403` cu HTML (`Error 403 (Forbidden)!!1`), nu JSON.
Nu se confunda cu „nu am permisiuni pe date".

## 2. Creează OAuth client (Web application)

`https://console.cloud.google.com/apis/credentials` → **Create credentials → OAuth client ID**
→ tip **Web application** → la *Authorized redirect URIs*:

```
https://backend.composio.dev/api/v3/toolkits/auth/callback
```

Tipul **Desktop app** nu funcționează: nu acceptă redirect https.
Notează `client_id` și `client_secret`.

## 3. Adaugă scope-urile în consent screen

`https://console.cloud.google.com/apis/credentials/consent` → **Data access** →
**Add or remove scopes** → adaugă manual:

```
https://www.googleapis.com/auth/classroom.courses.readonly
https://www.googleapis.com/auth/classroom.rosters
https://www.googleapis.com/auth/classroom.profile.emails
```

Dacă ecranul e **External / Testing**: adaugă adresa profesorului la **Test users**, altfel tokenul
expiră în 7 zile.

## 4. Creează auth config custom în Composio

Conexiunea **managed** a Composio are scope-uri fixe și nu poate primi `classroom.profile.emails`.
Ai nevoie de un auth config **custom**, cu credențialele tale:

```bash
composio dev init          # o dată per director de lucru
composio dev auth-configs create classroom-audit \
  --toolkit google_classroom --auth-scheme OAUTH2 \
  --scopes "https://www.googleapis.com/auth/classroom.courses.readonly,\
https://www.googleapis.com/auth/classroom.rosters,\
https://www.googleapis.com/auth/classroom.profile.emails" \
  --custom-credentials '{"client_id":"<CLIENT_ID>","client_secret":"<CLIENT_SECRET>"}'
```

Echivalent din dashboard: **Auth Configs → Create**, toolkit Google Classroom, OAuth2,
„own credentials", aceleași trei scope-uri.

## 5. Conectează contul profesorului

Dashboard → **Auth Configs → classroom-audit → Add connection** → autorizează cu adresa
profesorului. La ecranul Google trebuie să apară o permisiune de tipul
„View the email addresses of people in your classes".

Sau din CLI:

```bash
composio link google_classroom --alias classroom-audit --no-browser --no-wait
```

**Scope-urile intră în token doar la autorizare.** După orice modificare de scope: șterge conexiunea
veche și reconectează. Un token emis anterior nu capătă scope-uri noi.

## 6. Verifică (obligatoriu înainte de orice audit)

```bash
composio proxy https://classroom.googleapis.com/v1/userProfiles/me \
  --toolkit google_classroom --account <selector>
```

Succes = răspunsul conține `"emailAddress": "...@..."`.

Dacă lipsește, verifică în ordine: scope în **Data access** → scope în **auth config** →
**reconectare**. Toate trei trebuie să fie adevărate simultan.

## 7. Gmail pentru trimitere

Classroom/Drive nu au scope de Gmail, deci e nevoie de o conexiune separată pe adresa profesorului:

```bash
composio link gmail --alias gmail-prof --no-browser --no-wait
composio proxy "https://gmail.googleapis.com/gmail/v1/users/me/profile" \
  --toolkit gmail --account <selector>
```

Verifică `emailAddress` **înainte** de trimitere. `mail_students.py` face singur verificarea și
refuză să trimită din alt cont.

## 8. Drive pentru arhive și notebook-uri

```bash
composio proxy "https://www.googleapis.com/drive/v3/about?fields=user" \
  --toolkit googledrive --account <selector>
```

Răspunsul proxy-ului pentru `files/<id>?alt=media` e **JSON**, nu binar:
`{"binary_data": {"url": "<URL semnat>", "size": N}}`. Scriptul descarcă de la `url`.

Dacă Drive API direct dă `403 ... has not been used in project`, rămâi pe proxy — nu e nevoie să
activezi API-ul în proiectul tău.

---

## Anexă: conexiuni care trăiesc într-un dev project

Conexiunile create după `composio dev init` aparțin unui user `pg-test-...` și sunt vizibile doar
pentru `composio dev ...` rulat **din directorul cu `.composio`**. `composio proxy` din profile-ul
normal nu le vede.

În acest caz, `resolve_emails.py` acceptă transportul dev:

```bash
python3 scripts/resolve_emails.py --course-id <ID> --out ./audit/data/emails.json \
  --dev-cwd /path/cu/.composio --dev-user-id pg-test-...
```

Restul scripturilor (fetch, repo, drive, mail) nu au nevoie de scope-uri suplimentare și merg prin
proxy normal.

Verificare rapidă a identității unei conexiuni dev:

```bash
composio dev connected-accounts list --toolkits google_classroom
composio dev playground-execute GOOGLE_CLASSROOM_USER_PROFILES_GET \
  -d '{"userId":"me"}' --user-id <pg-test-id> --dangerously-allow
```
