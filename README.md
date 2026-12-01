# Tulip Schilderwerken

Complete Nederlandstalige website en beheeromgeving voor een schildersbedrijf in
Groningen. Gebouwd met Django 5.2, SQLite, Tailwind CSS en vanilla JavaScript.

De openbare site bevat een hero, acties, diensten, werkwijze, projectgalerij,
reviews, FAQ, offerteformulier, werkgebied en juridische pagina's. Via
`/dashboard/` beheert u alle inhoud en binnenkomende offerteaanvragen.

---

## Snel starten

### Vereisten

- Python 3.11 of nieuwer (getest met 3.12)
- Node.js 18 of nieuwer (alleen nodig om de CSS te bouwen)
- Geen database-server nodig: SQLite zit inbegrepen

### Installatie

```powershell
# 1. Maak en activeer een virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Installeer Python-afhankelijkheden
pip install -r requirements.txt

# 3. Installeer frontend-afhankelijkheden en bouw de CSS
npm install
npm run build:css

# 4. Zet de database klaar en vul demo-inhoud
python manage.py migrate
python manage.py seed_demo --demo-leads

# 5. Start de ontwikkelserver
python manage.py runserver
```

Open daarna:

- Website: <http://127.0.0.1:8000/>
- Beheer: <http://127.0.0.1:8000/login/>

Op macOS/Linux gebruikt u `source .venv/bin/activate` in plaats van het
PowerShell-activeringsscript.

### Inloggen

| Gebruiker | Wachtwoord |
| --------- | ---------- |
| `admin`   | `TulipGroningen2026!` |

Het account wordt alleen bij de **eerste** uitvoer van `seed_demo` aangemaakt.
Bestaande wachtwoorden worden nooit overschreven. Wijzig het wachtwoord direct
na de eerste login via **Mijn account** in het dashboard, of met:

```powershell
python manage.py changepassword admin
```

> De standaardgegevens zijn bedoeld voor lokaal gebruik. Gebruik ze nooit op een
> publieke productieserver.

---

## Demo-inhoud

`seed_demo` plaatst realistische Nederlandse voorbeeldinhoud: instellingen,
acties, diensten, projecten met foto's, reviews, FAQ's, privacytekst en
algemene voorwaarden.

```powershell
# Inhoud (opnieuw) plaatsen; bestaande content wordt vervangen
python manage.py seed_demo

# Ook voorbeeld-aanvragen toevoegen
python manage.py seed_demo --demo-leads

# Bestaande aanvragen wissen en opnieuw vullen
python manage.py seed_demo --demo-leads --reset-leads

# Eigen wachtwoord voor het admin-account bij eerste aanmaak
python manage.py seed_demo --password "MijnSterkWachtwoord!"
```

De gebruikte stockfoto's staan in `seed_assets/`. Zie `seed_assets/CREDITS.md`
voor de herkomst. Vervang ze door eigen projectfoto's voordat de site live gaat.

---

## Beheeromgeving

Na inloggen op `/login/` vindt u:

- **Overzicht** – kerncijfers en de nieuwste aanvragen
- **Offerteaanvragen** – filteren, zoeken, status wijzigen, interne notitie en
  privéfoto's bekijken
- **Aanbiedingen** – acties met badge, geldigheidsdatum en afbeelding
- **Diensten** – titel, omschrijving, kenmerken en icoon
- **Projecten** – projecten met meerdere foto's, sorteren en uploaden
- **Reviews** – beoordelingen met sterren, bron en publicatiestatus
- **FAQ** – vragen en antwoorden
- **Instellingen** – bedrijfsgegevens, hero, werkgebied, privacytekst en
  voorwaarden
- **Mijn account** – wachtwoord wijzigen

Statussen van aanvragen: `Nieuw`, `In behandeling`, `Offerte verstuurd` en
`Afgerond`.

### Offerteformulier

Het formulier op de homepage slaat aanvragen op in de database en verstuurt een
melding per e-mail. Standaard wordt die e-mail naar de console geprint. Foto's
worden **buiten** de openbare media-map opgeslagen en zijn alleen voor ingelogde
beheerders bereikbaar via het dashboard.

Beveiliging:

- Verplichte AVG-toestemming
- Nederlandse postcode- en telefoonvalidatie
- Honeypotveld en een ondertekend tijdstoken (minimaal 2 seconden invultijd)
- Maximaal 5 foto's per aanvraag, gevalideerd op type, formaat en resolutie
- Inlogbeveiliging: na 5 mislukte pogingen 15 minuten blokkade

---

## Projectstructuur

```
config/                 Django-instellingen en URL-routing
core/                   Openbare modellen, formulieren, views en images
  management/commands/  seed_demo
  templatetags/         iconen, afbeeldingen en hulpfilters
dashboard/              Beheeromgeving (auth, CRUD, leads)
templates/              Alle HTML-templates ( publiek + dashboard )
static/                 CSS-bron, gebouwde CSS, JS, lettertypen en afbeeldingen
seed_assets/            Voorbeeldfoto's voor seed_demo
media/public/           Openbare uploads (hero, projecten, acties)
media/private/          Privé-uploads van klanten (nooit publiek geserveerd)
```

### CSS opnieuw bouwen

Na wijzigingen in templates, Tailwind-klassen of `static/src/input.css`:

```powershell
npm run build:css
```

Tijdens ontwikkeling kan `npm run watch:css` in een tweede terminal draaien.

---

## Tests

```powershell
python manage.py test
```

De tests dekken onder meer:

- Publieke pagina's, Nederlandse content en Schema.org JSON-LD
- Offertevalidatie (postcode, telefoon, toestemming, honeypot, token)
- Opslaan en privé houden van geüploade foto's
- Inloggen, staff-restrictie en throttling
- CRUD en publiceren/verbergen in het dashboard
- Sitemap en `robots.txt`

---

## Productie-checklist

1. **Omgevingsvariabelen** – kopieer `.env.example` naar `.env` en vul alle
   waarden in. Zet minimaal:
   - `DJANGO_DEBUG=0`
   - `DJANGO_SECRET_KEY` (lange, willekeurige waarde)
   - `DJANGO_ALLOWED_HOSTS` (bijv. `tulipschilderwerken.nl,www.tulipschilderwerken.nl`)
   - `SITE_URL=https://tulipschilderwerken.nl`
   - `DJANGO_CSRF_TRUSTED_ORIGINS=https://tulipschilderwerken.nl`
2. **HTTPS** – zet de site achter een reverse proxy met TLS. De instellingen
   forceren HTTPS, HSTS en beveiligde cookies zodra `DJANGO_DEBUG=0`.
3. **Static files** – voer `python manage.py collectstatic` uit. WhiteNoise
   serveert de gecomprimeerde bestanden; er is geen aparte webserver nodig.
4. **Media** – openbare uploads in `media/public/` moeten door de webserver
   worden geserveerd. Privé-uploads in `media/private/` mogen **nooit** direct
   bereikbaar zijn; alleen de dashboard-view geeft toegang.
5. **Database** – maak regelmatig een back-up van `db.sqlite3`. Voor zwaardere
   omgevingen kan later worden overgestapt op PostgreSQL.
6. **E-mail** – stel SMTP in via `DJANGO_EMAIL_BACKEND`,
   `DJANGO_EMAIL_HOST`, `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_HOST_USER`,
   `DJANGO_EMAIL_HOST_PASSWORD`, `DJANGO_EMAIL_USE_TLS` en
   `LEAD_NOTIFICATION_EMAIL`.
7. **Wachtwoord** – wijzig het standaardwachtwoord van `admin` direct.
8. **Inhoud** – vervang alle placeholders (zie hieronder) en controleer de
   juridische teksten.
9. **Back-ups en logging** – richt back-ups van database en media in en
   controleer de serverlogs.

### Omgevingsvariabelen

Zie `.env.example` voor het volledige overzicht. De applicatie leest `.env`
automatisch in zonder extra dependency; echte omgevingsvariabelen hebben
voorrang.

---

## Belangrijk: placeholders en demo-inhoud

De volgende gegevens zijn **voorbeelden** en moeten voor livegang worden
vervangen of gecontroleerd:

- Telefoonnummer `050 - 123 4567`, WhatsApp `06 - 12 34 56 78` en e-mailadres
  `info@tulipschilderwerken.nl`
- Adres `Oude Boteringestraat 24, 9712 GK Groningen`
- KvK `01234567` en BTW `NL001234567B01`
- Google-score `4,9` en het aantal reviews `127`
- Alle reviews, projectomschrijvingen en projectfoto's
- Privacyverklaring en algemene voorwaarden: laat deze juridisch controleren
- De stockfoto's in `seed_assets/` en `static/img/`

De teksten zijn met zorg geschreven, maar vormen geen juridisch advies.

### Stockfoto's

De demofoto's komen van Pexels en zijn vrij te gebruiken volgens de
Pexels-licentie. Zie `seed_assets/CREDITS.md` voor de exacte bronvermelding.
Voor een professionele uitstraling is het aan te raden eigen projectfoto's te
gebruiken.

> Tijdens de bouw was onvoldoende tegoed beschikbaar voor AI-beeldgeneratie.
> Daarom is gekozen voor hoogwaardige stockfotografie van Pexels. Alle
> afbeeldingen zijn lokaal opgeslagen en worden als WebP met meerdere formaten
> geserveerd.

---

## Deploy op Render (gratis testomgeving)

Het project is voorbereid op een gratis Render-webservice met een gratis
Render Postgres-database. Er staat een kant-en-klare `render.yaml` in de root.

### Snelste route: Blueprint

1. Push de code naar GitHub (de repository moet bereikbaar zijn voor Render).
2. Ga in het Render Dashboard naar **New → Blueprint**.
3. Kies de repository. Render leest `render.yaml` en maakt zowel de website
   als de database aan.
4. Vul bij de eerste deploy het env-var `DJANGO_ADMIN_PASSWORD` in met een
   sterk wachtwoord. `DJANGO_SECRET_KEY` wordt automatisch gegenereerd.
5. Wacht tot de deploy klaar is en open de `.onrender.com`-URL.

### Handmatige route

- **Webservice**: Python, build command
  `pip install -r requirements.txt && python manage.py collectstatic --noinput`,
  start command `bash scripts/render_start.sh`.
- **Database**: maak een Postgres-database aan en koppel de interne
  connection string aan de webservice als `DATABASE_URL`.
- **Env-vars**: `DJANGO_DEBUG=0`, `DJANGO_SECURE_SSL=1`,
  `DJANGO_SERVE_MEDIA=1`, `DJANGO_SECRET_KEY=<lang en willekeurig>`,
  `DJANGO_ADMIN_PASSWORD=<sterk wachtwoord>` en `PYTHON_VERSION=3.12.1`.
- **Git-toegang**: Render moet de repository kunnen ophalen. Koppel in het
  Render Dashboard uw GitHub-account, of installeer de Render GitHub App op
  de repository, of gebruik een publieke repository. Maak de repository
  daarna zo nodig weer privé; houd demo- en geheime bestanden uit git.
- **CLI-route**: met de Render CLI (`render login`, `render workspace set`,
  `render postgres create`, `render services create`) kunt u hetzelfde
  automatiseren; `render blueprints validate render.yaml` controleert de
  blueprint.

### Testomgeving

Deze code is getest op Render (gratis plan). Uitrolscript:
`scripts/render_start.sh`. Healthcheck: `/healthz` (retourneert `ok`).

### Wat u moet weten over het gratis plan

- De service slaapt na 15 minuten inactiviteit. Het eerste bezoek daarna kan
  ongeveer een minuut duren.
- Er is **geen permanente schijf**. Openbare uploads worden bij iedere
  herstart opnieuw uit `seed_assets/` opgebouwd. Wijzigingen die u via het
  dashboard aan afbeeldingen maakt, blijven dus niet bewaard.
- De Postgres-database blijft wel bewaard, inclusief offerteaanvragen.
- Gratis Postgres-databases van Render verlopen na 30 dagen. Voor een
  langdurige omgeving is een betaald plan of externe database nodig.
- Het startscript (`scripts/render_start.sh`) voert automatisch `migrate` en
  `ensure_demo` uit. `ensure_demo` vult alleen wanneer de database of media-map
  leeg is, zodat bestaande aanvragen niet worden overschreven.

### Lokaal testen met productie-instellingen

```powershell
$env:DJANGO_DEBUG = "0"
$env:DJANGO_SECRET_KEY = "een-lange-willekeurige-waarde-voor-lokaal-testen"
$env:DJANGO_SERVE_MEDIA = "1"
python manage.py collectstatic --noinput
python manage.py runserver
```

---

## Technische notities

- **Tailwind** wordt lokaal gecompileerd en geminificeerd; er is geen CDN.
- **Lettertypen** Inter en Fraunces worden self-hosted als variabele WOFF2-bestanden.
- **Afbeeldingen** worden bij upload omgezet naar WebP-varianten en voorzien van
  afmetingen om layout shifts te voorkomen. Project- en herofoto's worden lazy
  of eager geladen zoals passend.
- **SEO** – Nederlandse meta tags, canonical-URL's, Open Graph, sitemap,
  `robots.txt` en Schema.org `HousePainter`/`LocalBusiness` JSON-LD.
- **Toegankelijkheid** – semantische koppen, skip-link, zichtbare focusstijlen,
  aria-attributen en een mobiele CTA-balk met `Bel direct`, `WhatsApp` en
  `Gratis offerte`.

---

## Licentie

De applicatiecode is eigendom van de opdrachtgever. Stockfoto's vallen onder de
Pexels-licentie; zie `seed_assets/CREDITS.md`.
