"""Populate the site with realistic Dutch demo content.

Usage:
    python manage.py seed_demo
    python manage.py seed_demo --demo-leads --reset-leads
"""

from datetime import timedelta
from pathlib import Path

import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core.constants import SERVICE_TYPES
from core.images import save_public_image
from core.models import (
    FAQ,
    Offer,
    Project,
    ProjectImage,
    QuotePhoto,
    QuoteRequest,
    Review,
    Service,
    SiteSettings,
)

SEED_DIR = Path(settings.BASE_DIR) / "seed_assets"

OFFERS = [
    {
        "title": "9% btw op al het binnenschilderwerk",
        "description": (
            "Woont u langer dan twee jaar in uw woning? Dan valt schilderwerk aan de "
            "binnenkant onder het verlaagde btw-tarief van 9%. Wij rekenen dit automatisch "
            "voor u door in de offerte, zonder dat u er iets voor hoeft te doen."
        ),
        "badge": "9% BTW",
        "valid_until": None,
    },
    {
        "title": "Gratis kleur- en materiaaladvies",
        "description": (
            "Twijfelt u tussen tinten of soorten verf? Bij een opdracht vanaf drie kamers "
            "komen wij langs voor een gratis adviesgesprek. We nemen kleurstalen mee en "
            "denken mee over een frisse, samenhangende afwerking."
        ),
        "badge": "Gratis advies",
        "valid_until": None,
    },
    {
        "title": "Voorjaarsactie: plafonds extra voordelig",
        "description": (
            "Laat u in het voorjaar meerdere plafonds schilderen, dan verzorgen wij het "
            "bijwerken van kleine scheuren gratis. Zo profiteert u van een strak resultaat "
            "tegen een vriendelijke prijs."
        ),
        "badge": "Voorjaarsactie",
        "valid_until": None,
    },
]

SERVICES = [
    {
        "title": "Wanden & plafonds",
        "description": (
            "Strakke wanden en plafonds zonder strepen of kleurverschillen. We stucen bij, "
            "schilderen stofarm en beschermen uw meubels en vloer zorgvuldig."
        ),
        "features": "Strakke, egale afwerking\nStofarm schilderen\nMeubels en vloeren beschermd\nHoogwaardige latex van Sigma en Sikkens",
        "icon": "walls",
    },
    {
        "title": "Kozijnen, deuren & trappen",
        "description": (
            "Van een enkele deur tot een compleet trappenhuis. We schuren, gronden en "
            "lakken met oog voor detail, zodat elk kozijn en elke trap weer jaren meegaat."
        ),
        "features": "Schuren, gronden en aflakken\nKier- en oneffenheden herstellen\nBinnen- en buitenschilderwerk\nDroge, krasvaste aflak",
        "icon": "doors",
    },
    {
        "title": "Voorbereiding & herstel",
        "description": (
            "Goed schilderwerk begint bij een goede basis. We herstellen scheuren, "
            "behandelen houtrot en zorgen dat de verf optimaal hecht op elke ondergrond."
        ),
        "features": "Scheuren en gaten herstellen\nHoutrot behandelen\nOndergrond reinigen en gronden\nAdvies over onderhoud",
        "icon": "prep",
    },
    {
        "title": "Kleur- & materiaaladvies",
        "description": (
            "Kleur maakt het verschil. We denken mee over tinten, afwerking en materiaal, "
            "passend bij uw interieur, lichtinval en budget."
        ),
        "features": "Persoonlijk kleuradvies\nKleurstalen ter plaatse\nAdvies over verfsoorten\nAfgestemd op uw interieur",
        "icon": "advice",
    },
]

PROJECTS = [
    {
        "title": "Complete woonkamer in Helpman",
        "location": "Helpman",
        "description": (
            "Wanden en plafonds in een rustige, warme tint geschilderd. De hoge plafonds "
            "kregen extra aandacht, zodat het licht mooi verdeeld wordt over de ruimte."
        ),
        "image": "project-helpman.jpg",
    },
    {
        "title": "Trappenhuis opnieuw afgelakt in Beijum",
        "location": "Beijum",
        "description": (
            "Het trappenhuis was jaren niet onderhouden. We hebben grondig geschuurd, "
            "oneffenheden hersteld en de trap in een frisse, krasvaste lak afgewerkt."
        ),
        "image": "project-beijum.jpg",
    },
    {
        "title": "Woonkamer en keuken in Meerstad",
        "location": "Meerstad",
        "description": (
            "Een nieuwbouwwoning kreeg een persoonlijk tintje. Wand, plafond en "
            "keukenachterwand zijn in samenhang geschilderd voor een rustige basis."
        ),
        "image": "project-meerstad.jpg",
    },
    {
        "title": "Kozijnen en deuren in Haren",
        "location": "Haren",
        "description": (
            "Alle binnendeuren en kozijnen van een jaren-dertig woning zijn geschuurd, "
            "gegrond en afgelakt. De originele details bleven daarbij behouden."
        ),
        "image": "project-haren.jpg",
    },
    {
        "title": "Woonkamer opgefrist in Corpus den Hoorn",
        "location": "Corpus den Hoorn",
        "description": (
            "Een lichte woonkamer kreeg een nieuwe, zachte wandkleur en een strak "
            "plafond. De bestaande meubels zijn tijdens het werk zorgvuldig afgedekt."
        ),
        "image": "project-corpus.jpg",
    },
    {
        "title": "Slaapkamers geschilderd in Zuidhorn",
        "location": "Zuidhorn",
        "description": (
            "Twee slaapkamers en een overloop zijn in één keer aangepakt. Strak werk, "
            "weinig overlast en een resultaat dat meteen klaar is om in te trekken."
        ),
        "image": "project-zuidhorn.jpg",
    },
]

REVIEWS = [
    {
        "name": "Sanne de Vries",
        "location": "Helpman",
        "rating": 5,
        "text": (
            "Van de eerste opname tot de oplevering was alles goed geregeld. Het team "
            "werkte netjes, de woonkamer was elke dag opgeruimd en het resultaat is "
            "precies zoals we het voor ogen hadden."
        ),
        "source": "Google",
    },
    {
        "name": "Mark Jansen",
        "location": "Beijum",
        "rating": 5,
        "text": (
            "Ons trappenhuis ziet er weer als nieuw uit. Duidelijk over de prijs, geen "
            "verrassingen achteraf en heel vriendelijk geholpen. Zeker een aanrader in "
            "Groningen."
        ),
        "source": "Google",
    },
    {
        "name": "Ingrid Bakker",
        "location": "Haren",
        "rating": 5,
        "text": (
            "Fijn meegedacht over de kleuren. Ik vond het lastig kiezen, maar het advies "
            "was precies goed. De deuren en kozijnen zijn strak afgelakt en het huis voelt "
            "weer fris."
        ),
        "source": "Google",
    },
    {
        "name": "Peter en Linda",
        "location": "Meerstad",
        "rating": 5,
        "text": (
            "Snel een offerte ontvangen en de afspraken werden netjes nagekomen. Ze hebben "
            "goed beschermd gewerkt en de keuken en woonkamer zien er prachtig uit."
        ),
        "source": "Werkspot",
    },
    {
        "name": "Marieke Mulder",
        "location": "Corpus den Hoorn",
        "rating": 5,
        "text": (
            "Prettig contact en een eerlijke prijs. Het schilderwerk is netjes uitgevoerd "
            "en ze hebben zelfs een klein plekje op de muur kosteloos bijgewerkt. Top service."
        ),
        "source": "Google",
    },
    {
        "name": "Johan Smit",
        "location": "Zuidhorn",
        "rating": 4,
        "text": (
            "Goed werk geleverd en netjes opgeruimd. De planning schoof een dagje op door "
            "het weer, maar dat werd duidelijk gecommuniceerd. Resultaat is dik in orde."
        ),
        "source": "Google",
    },
]

FAQS = [
    {
        "question": "Hoe snel kan ik een offerte verwachten?",
        "answer": (
            "Na uw aanvraag nemen we binnen één werkdag contact met u op. Meestal plannen "
            "we binnen enkele dagen een vrijblijvende opname in. De offerte ontvangt u "
            "vervolgens binnen 24 uur na de opname."
        ),
    },
    {
        "question": "Geldt het verlaagde btw-tarief van 9% voor mij?",
        "answer": (
            "Het verlaagde tarief geldt voor schilderwerk aan woningen die ouder zijn dan "
            "twee jaar, mits de woning als woning wordt gebruikt. Wij checken dit met u en "
            "verwerken het juiste tarief in de offerte."
        ),
    },
    {
        "question": "Werken jullie ook buiten Groningen?",
        "answer": (
            "We werken in de stad Groningen en in omliggende plaatsen zoals Haren, "
            "Meerstad, Zuidhorn, Bedum en Hoogezand. Twijfelt u of uw adres binnen ons "
            "werkgebied valt? Bel of stuur een bericht, dan kijken we het samen na."
        ),
    },
    {
        "question": "Moet ik zelf verf en materiaal regelen?",
        "answer": (
            "Nee, dat hoeft niet. Wij zorgen voor professionele verf en materialen van "
            "merken als Sigma en Sikkens. In de offerte staat welk materiaal we gebruiken, "
            "zodat u precies weet waar u aan toe bent."
        ),
    },
    {
        "question": "Hoe lang duurt het schilderwerk?",
        "answer": (
            "Dat hangt af van de ruimtes en de staat van de ondergrond. Een woonkamer "
            "duurt vaak twee tot drie dagen; een compleet trappenhuis of meerdere kamers "
            "langer. In de offerte geven we een realistische planning."
        ),
    },
    {
        "question": "Beschermen jullie mijn meubels en vloer?",
        "answer": (
            "Ja. We dekken meubels en vloeren zorgvuldig af en werken stofarm. Aan het "
            "einde van elke werkdag ruimen we op, zodat u gewoon in uw woning kunt blijven."
        ),
    },
    {
        "question": "Krijg ik garantie op het schilderwerk?",
        "answer": (
            "Op ons schilderwerk geven we 12 maanden garantie, mits het werk volgens ons "
            "onderhoudsadvies wordt behandeld. Zichtbare gebreken kunt u binnen zeven "
            "dagen na oplevering melden; we lossen dit netjes op."
        ),
    },
    {
        "question": "Kan ik foto's meesturen met mijn aanvraag?",
        "answer": (
            "Ja, dat mag en helpt ons enorm. U kunt maximaal vijf foto's uploaden via het "
            "offerteformulier. De foto's worden privé opgeslagen en alleen door ons "
            "bekeken om uw aanvraag goed te kunnen beoordelen."
        ),
    },
]

PRIVACY_TEXT = """Wij verzamelen alleen de gegevens die u zelf aan ons verstrekt via het offerteformulier of in contact met ons.

Naam, telefoonnummer en e-mailadres
Postcode en huisnummer
Het type schilderwerk en uw toelichting
Foto's van de ruimte, als u die vrijwillig uploadt
IP-adres en tijdstip van de aanvraag, alleen voor beveiliging en spampreventie

Uw gegevens worden uitsluitend gebruikt om uw aanvraag te beoordelen, contact met u op te nemen en een offerte uit te brengen. Wij gebruiken uw gegevens niet voor marketing en verkopen ze niet aan derden.

Door het offerteformulier te versturen geeft u expliciete toestemming voor het verwerken van uw gegevens ten behoeve van uw aanvraag. Deze toestemming kunt u op elk moment intrekken door contact op te nemen.

Wij bewaren aanvragen maximaal 24 maanden, tenzij een opdracht uit de aanvraag voortkomt. In dat geval bewaren wij de gegevens conform de wettelijke administratieplicht. Geüploade foto's verwijderen wij zodra de aanvraag is afgerond.

Foto's worden opgeslagen buiten de openbaar toegankelijke map en zijn alleen zichtbaar voor beheerders. Onze website gebruikt beveiligde verbindingen en we beperken toegang tot persoonsgegevens tot wat nodig is.

U heeft het recht om uw gegevens in te zien, te corrigeren, te laten verwijderen of de verwerking te beperken. Stuur hiervoor een bericht naar ons e-mailadres. Wij reageren binnen 30 dagen."""

TERMS_TEXT = """Deze voorwaarden zijn van toepassing op alle offertes, opdrachten en overige diensten van Tulip Schilderwerken. Afwijkingen zijn alleen geldig indien schriftelijk overeengekomen.

Artikel 1 – Offertes
Alle offertes zijn vrijblijvend en 30 dagen geldig, tenzij anders vermeld. Prijzen zijn inclusief btw, tenzij expliciet anders aangegeven. Op arbeidsloon voor woningen ouder dan twee jaar wordt het verlaagde btw-tarief van 9% toegepast, mits wettelijk toegestaan.

Artikel 2 – Uitvoering
De opdracht wordt uitgevoerd volgens de afspraken in de offerte en volgens goed vakmanschap. De klant zorgt voor vrije toegang tot de te schilderen ruimtes. Tulip Schilderwerken werkt netjes en beschermt meubels en vloeren waar nodig.

Artikel 3 – Meerwerk
Werkzaamheden die niet in de offerte zijn opgenomen, worden alleen na overleg en schriftelijke bevestiging uitgevoerd. Meerwerk wordt apart gefactureerd.

Artikel 4 – Oplevering en garantie
Na oplevering krijgt de klant de gelegenheid het werk te controleren. Zichtbare gebreken dienen binnen 7 dagen schriftelijk te worden gemeld. Op het uitgevoerde schilderwerk geldt een garantie van 12 maanden, mits het werk volgens de onderhoudsadviezen wordt behandeld.

Artikel 5 – Betaling
Facturen dienen binnen 14 dagen na factuurdatum te worden betaald. Bij betalingstermijnoverschrijding zijn wettelijke rente en incassokosten verschuldigd.

Artikel 6 – Aansprakelijkheid
Tulip Schilderwerken is niet aansprakelijk voor indirecte schade, tenzij er sprake is van opzet of grove nalatigheid. Aansprakelijkheid is beperkt tot het bedrag dat in het betreffende geval door de verzekering wordt uitbetaald.

Artikel 7 – Geschillen
Op deze voorwaarden is Nederlands recht van toepassing. Geschillen worden in overleg opgelost; als dat niet lukt, zijn de bevoegde rechters in Groningen van toepassing."""

DEMO_LEADS = [
    {
        "name": "Els van Dijk",
        "phone": "06 12345678",
        "email": "els.vandijk@example.nl",
        "postal_code": "9712 GK",
        "house_number": "14",
        "service_type": "binnen",
        "message": "Graag willen we de woonkamer en hal laten schilderen. De muren zijn nu donker en we willen graag naar een lichte tint.",
        "status": QuoteRequest.Status.NEW,
        "days_ago": 1,
    },
    {
        "name": "Ruben de Boer",
        "phone": "050 1234567",
        "email": "ruben.deboer@example.nl",
        "postal_code": "9742 AB",
        "house_number": "8A",
        "service_type": "houtrot",
        "message": "Er zit houtrot in de kozijnen aan de achterkant van de woning. Graag een inspectie en offerte.",
        "status": QuoteRequest.Status.IN_PROGRESS,
        "days_ago": 4,
    },
    {
        "name": "Fatima El Amrani",
        "phone": "06 98765432",
        "email": "fatima.elamrani@example.nl",
        "postal_code": "9728 CD",
        "house_number": "22",
        "service_type": "spuitwerk",
        "message": "Wij hebben een nieuwbouwwoning en willen de wanden en plafonds laten spuiten. Het gaat om ongeveer 120 m2.",
        "status": QuoteRequest.Status.QUOTE_SENT,
        "days_ago": 9,
    },
    {
        "name": "Kees Bakker",
        "phone": "06 11223344",
        "email": "kees.bakker@example.nl",
        "postal_code": "9471 CE",
        "house_number": "5",
        "service_type": "behang",
        "message": "Het behang in de slaapkamer laat los. Graag verwijderen en opnieuw behangen.",
        "status": QuoteRequest.Status.DONE,
        "days_ago": 20,
    },
]


class Command(BaseCommand):
    help = "Vult de database met Nederlandse demo-inhoud en maakt het beheerdersaccount aan."

    def add_arguments(self, parser):
        parser.add_argument(
            "--demo-leads",
            action="store_true",
            help="Voeg voorbeeld-offerteaanvragen toe aan het dashboard.",
        )
        parser.add_argument(
            "--reset-leads",
            action="store_true",
            help="Verwijder bestaande offerteaanvragen voordat demo-aanvragen worden toegevoegd.",
        )
        parser.add_argument(
            "--password",
            default="Tulip1234",
            help="Wachtwoord voor het account bij de eerste keer aanmaken.",
        )

    def handle(self, *args, **options):
        if not SEED_DIR.exists():
            raise CommandError(
                f"Map '{SEED_DIR.name}' met voorbeeldfoto's ontbreekt. "
                "Zie README.md voor de vereiste bestanden."
            )

        with transaction.atomic():
            self._seed_content()
            self._create_admin(options["password"])
            if options["demo_leads"]:
                self._seed_leads(reset=options["reset_leads"])

        self.stdout.write(self.style.SUCCESS("Demo-inhoud is geplaatst."))
        self.stdout.write(f"  Website:   {settings.SITE_URL}/")
        self.stdout.write(f"  Dashboard: {settings.SITE_URL}/login/")
        self.stdout.write("  Account:   admin")
        self.stdout.write(f"  Wachtwoord: {options['password']} (alleen bij eerste aanmaak)")

    # ------------------------------------------------------------- content
    def _seed_content(self):
        site = SiteSettings.get_solo()
        site.company_name = "Tulip Schilderwerken"
        site.tagline = "Binnenschilderwerk & onderhoud in Groningen"
        site.phone = "050 - 123 4567"
        site.email = "info@tulipschilderwerken.nl"
        site.whatsapp = "06 - 12 34 56 78"
        site.street = "Oude Boteringestraat 24"
        site.postal_code = "9712 GK"
        site.city = "Groningen"
        site.kvk_number = "01234567"
        site.btw_number = "NL001234567B01"
        site.opening_hours = "Maandag t/m vrijdag: 08:00 – 17:00\nZaterdag: op afspraak"
        site.google_rating = "4.9"
        site.google_review_count = 127
        site.announcement_active = True
        site.announcement_text = "9% BTW op schilderwerk aan woningen ouder dan 2 jaar"
        site.hero_kicker = "Binnenschilderwerk in Groningen"
        site.hero_title = "Binnenschilderwerk met oog voor detail"
        site.hero_highlight = "oog voor detail"
        site.hero_subtitle = (
            "Van wanden en plafonds tot kozijnen, deuren en trappen. Tulip Schilderwerken "
            "zorgt voor een strakke afwerking, netjes werk en een huis waar u meteen "
            "anders binnenkomt."
        )
        site.hero_image_alt = "Lichte, pas geschilderde woonkamer met hoge ramen"
        site.work_areas = (
            "Groningen Centrum\nHelpman\nStadspark\nCorpus den Hoorn\nBeijum\n"
            "Lewenborg\nPaddepoel\nVinkhuizen\nMeerstad\nHaren\nHoogezand\n"
            "Zuidhorn\nBedum\nWinsum\nLeek"
        )
        site.privacy_text = PRIVACY_TEXT
        site.terms_text = TERMS_TEXT
        site.save()

        hero_source = SEED_DIR / "hero-woonkamer.jpg"
        if hero_source.exists():
            site.hero_image = save_public_image(
                hero_source, "site/hero", "woonkamer-groningen", max_width=1800
            )
            site.save(update_fields=["hero_image", "updated_at"])

        Offer.objects.all().delete()
        for index, data in enumerate(OFFERS):
            Offer.objects.create(sort_order=index * 10, **data)

        Service.objects.all().delete()
        for index, data in enumerate(SERVICES):
            Service.objects.create(sort_order=index * 10, **data)

        Project.objects.all().delete()
        for index, data in enumerate(PROJECTS):
            project = Project.objects.create(
                title=data["title"],
                location=data["location"],
                description=data["description"],
                sort_order=index * 10,
            )
            source = SEED_DIR / data["image"]
            if source.exists():
                name = save_public_image(
                    source, "site/projects", data["location"], max_width=1600
                )
                ProjectImage.objects.create(
                    project=project, image=name, alt_text=data["title"], sort_order=0
                )

        Review.objects.all().delete()
        for index, data in enumerate(REVIEWS):
            Review.objects.create(sort_order=index * 10, **data)

        FAQ.objects.all().delete()
        for index, data in enumerate(FAQS):
            FAQ.objects.create(sort_order=index * 10, **data)

    # --------------------------------------------------------------- admin
    def _create_admin(self, password, username=None):
        User = get_user_model()
        username = username or os.environ.get("DJANGO_ADMIN_USERNAME", "Tulip")
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": "info@tulipschilderwerken.nl",
                "first_name": "Beheerder",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        changed = False
        if not user.is_staff:
            user.is_staff = True
            changed = True
        if not user.is_superuser:
            user.is_superuser = True
            changed = True
        if created:
            user.set_password(password)
            changed = True
        if changed:
            user.save()
        if created:
            self.stdout.write(f"  Beheerdersaccount '{username}' aangemaakt.")
        else:
            self.stdout.write(f"  Bestaand account '{username}' gevonden; wachtwoord ongewijzigd.")

    # --------------------------------------------------------------- leads
    def _seed_leads(self, reset=False):
        if reset:
            QuotePhoto.objects.all().delete()
            QuoteRequest.objects.all().delete()
        elif QuoteRequest.objects.exists():
            self.stdout.write(
                "  Bestaande aanvragen gevonden; demo-aanvragen niet opnieuw toegevoegd."
            )
            return

        allowed = {value for value, _label in SERVICE_TYPES}
        for data in DEMO_LEADS:
            service = data["service_type"] if data["service_type"] in allowed else ""
            lead = QuoteRequest.objects.create(
                name=data["name"],
                phone=data["phone"],
                email=data["email"],
                postal_code=data["postal_code"],
                house_number=data["house_number"],
                service_type=service,
                message=data["message"],
                consent=True,
                consent_at=timezone.now(),
                status=data["status"],
            )
            QuoteRequest.objects.filter(pk=lead.pk).update(
                created_at=timezone.now() - timedelta(days=data["days_ago"])
            )
        self.stdout.write(f"  {len(DEMO_LEADS)} demo-aanvragen toegevoegd.")
