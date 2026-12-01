from django.utils.translation import gettext_lazy as _

SERVICE_TYPES = [
    ("binnen", _("Binnenschilderwerk")),
    ("buiten", _("Buitenschilderwerk")),
    ("behang", _("Behangen")),
    ("houtrot", _("Houtrot herstel")),
    ("spuitwerk", _("Spuitwerk (latex spuiten)")),
    ("anders", _("Anders / weet ik nog niet")),
]

ICON_CHOICES = [
    ("walls", _("Wanden & plafonds")),
    ("doors", _("Kozijnen, deuren & trappen")),
    ("prep", _("Voorbereiding & herstel")),
    ("advice", _("Kleur- & materiaaladvies")),
    ("roller", _("Verfroller")),
    ("shield", _("Garantie / kwaliteit")),
]

REVIEW_SOURCES = [
    ("Google", _("Google")),
    ("Werkspot", _("Werkspot")),
    ("Facebook", _("Facebook")),
    ("Eigen klant", _("Eigen klant")),
]

QUOTE_STATUSES = [
    ("nieuw", _("Nieuw")),
    ("behandeling", _("In behandeling")),
    ("offerte_verstuurd", _("Offerte verstuurd")),
    ("afgerond", _("Afgerond")),
]

STATUS_CLASSES = {
    "nieuw": "bg-tulip-50 text-tulip-700 ring-tulip-200",
    "behandeling": "bg-amber-50 text-amber-700 ring-amber-200",
    "offerte_verstuurd": "bg-blue-50 text-blue-700 ring-blue-200",
    "afgerond": "bg-trust-50 text-trust-700 ring-trust-100",
}

POSTAL_CODE_RE = r"^[1-9][0-9]{3}\s?[A-Za-z]{2}$"
HOUSE_NUMBER_RE = r"^[0-9]{1,5}\s?[A-Za-z0-9-]{0,6}$"

WORK_AREAS_DEFAULT = """Groningen Centrum
Helpman
Stadspark
Corpus den Hoorn
Beijum
Lewenborg
Paddepoel
Vinkhuizen
Meerstad
Haren
Hoogezand
Zuidhorn
Bedum
Winsum
Leek"""

PROCESS_STEPS = [
    {
        "number": "01",
        "title": "Vrijblijvende opname",
        "description": "We komen langs, bekijken de ruimtes en bespreken uw wensen. U ontvangt binnen 24 uur een heldere offerte zonder verplichtingen.",
    },
    {
        "number": "02",
        "title": "Zorgvuldige voorbereiding",
        "description": "Meubels en vloeren beschermen we zorgvuldig. Beschadigingen en kieren herstellen we, zodat de verf strak hecht en mooi dekt.",
    },
    {
        "number": "03",
        "title": "Vakkundig schilderwerk",
        "description": "We werken netjes, stofarm en met hoogwaardige verf van merken als Sigma en Sikkens. Elke laag krijgt de tijd om goed te drogen.",
    },
    {
        "number": "04",
        "title": "Oplevering & garantie",
        "description": "Samen lopen we het werk na. Pas als alles naar wens is, ronden we af. U krijgt garantie op ons schilderwerk en een netjes opgeruimde ruimte.",
    },
]

VALUE_PROPS = [
    {
        "icon": "craft",
        "title": "Ervaren vakmensen",
        "text": "Lokaal team uit Groningen met oog voor detail.",
    },
    {
        "icon": "percent",
        "title": "9% BTW-voordeel",
        "text": "Op arbeidsloon bij woningen ouder dan 2 jaar.",
    },
    {
        "icon": "shield",
        "title": "Garantie op het werk",
        "text": "Duidelijke afspraken en garantie op schilderwerk.",
    },
    {
        "icon": "clock",
        "title": "Offerte binnen 24 uur",
        "text": "Snel, volledig en zonder verplichtingen.",
    },
]
