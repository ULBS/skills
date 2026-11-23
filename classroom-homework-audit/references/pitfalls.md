# Pitfalls

Capcane reale, în ordinea în care strică un audit.

## Classroom / API

- **Scope lipsă arată ca „date lipsă", nu ca eroare.** `emailAddress` dispare tăcut din răspuns dacă
  tokenul nu are `classroom.profile.emails`. Test: `userProfiles/me` — dacă `me` nu are email,
  nici rosterul nu va avea.
- **Adăugarea scope-ului în Google Cloud nu schimbă tokenul existent.** E nevoie de ștergerea
  conexiunii și reconectare. Se uită de fiecare dată.
- **Conexiunile managed ale Composio nu pot primi scope-uri noi.** E nevoie de auth config custom
  cu propriul OAuth client.
- **API dezactivat dă `403` cu HTML**, nu JSON — arată ca o problemă de permisiuni, deși e o
  problemă de configurare a proiectului.
- **Composio CLI desenează TUI când nu are TTY**: output ilizibil, o literă pe linie. Setează
  `TERM=dumb NO_COLOR=1 CI=1` ca să primești JSON.
- **API key-ul din `~/.composio/user_data.json` poate fi invalid pentru REST v3** în timp ce CLI-ul
  funcționează. Nu construi integrări pe REST direct.
- **Documentația Google nu se poate citi cu `curl`** din unele medii (403). Folosește
  `https://r.jina.ai/<url>` pentru text, iar pentru API folosește proxy-ul Composio.

## Roster și emailuri

- **Numele din Classroom nu sunt identificatori.** Același nume de familie poate aparține la doi
  studenți; potrivirea pe nume de familie dă adresa altcuiva. Cheia corectă e `userId`.
- **Numele compuse diferă între surse**: în Classroom `PODARIU-UNGUREANU`, în tabelele
  secretariatului `UNGUREANU`, iar adresa le lipește (`podariuungureanu`). Nu presupune o singură
  formă.
- **Diacritice și cratime murdare** în nume (`RĂDOI`, `MOȚ`, `CÎRSTEA`, `ALEXANDRU STAVAR-`).
  Normalizează NFKD și taie cratimele înainte de orice comparație de nume.
- **Nu genera adrese din tipar.** `prenume.nume` e greșit pentru majoritatea studenților cu nume
  compuse, iar o adresă greșită înseamnă email trimis altcuiva. Folosește API-ul.

## Fișiere și arhive

- **Owner-ul fișierelor din Drive e profesorul**, nu studentul (Classroom copiază submission-ul la
  predare). `owners.emailAddress` nu ajută.
- **Repo-urile nu sunt fișiere Drive**: apar doar în atașamentele de tip `link` (`_links`).
- **Atașamentele de tip link/YouTube nu au `driveFile`** → zero dovezi; spune asta explicit.
- **Proxy-ul Drive refuză răspunsuri peste ~250 MB**; marchează `not_downloaded`, nu întrerupe lotul.
- **`7z x` pe `.rar` poate ieși cu cod 2** după ce a extras corect. Numără fișierele, nu codul.
- **Repo 404 / privat** nu înseamnă „nu a predat" — cere să fie făcut public și raportează separat.
- **Notebook `RESULTS`**: un regex pe tot fișierul nimerește cuvântul din instrucțiuni. Verifică
  **ultimul** heading `RESULTS` și dacă are conținut sub el.
- **Commit-uri de la unelte** (`codex@localhost`, `claude@…`) nu dovedesc ritmul studentului.

## Raport

- **O singură metrică minte.** „commit-uri totale" favorizează push-ul final; raportează gap maxim,
  gap median, săptămâni active, zile de la ultimul commit.
- **Arhivele nu sunt repo.** Etichetează explicit tipul dovezii, altfel cititorul compară mere cu
  pere.
- **Caddy cu bind-mount pe fișier**: după editarea `Caddyfile`, `caddy reload` nu vede inode-ul nou.
  `docker restart caddy-proxy`, apoi verifică `curl -sI` (302 + 200, nu doar 302).

## Email

- **Nu trimite lotul înainte de un test către propria adresă**, confirmat de om.
- **Verifică `From`**: tokenul Gmail trebuie să fie al profesorului, nu al altui cont conectat.
- **După trimitere**: numără `in:sent`, verifică `To` unic, caută `from:mailer-daemon`, confirmă
  SPF/DKIM pe test.
- **Conținut**: persoana a 2-a singular, semnătură doar numele, disclaimer-ul AI obligatoriu.
