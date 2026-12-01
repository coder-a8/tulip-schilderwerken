"""Set (and rename) a superuser. Safe to run repeatedly.

Examples:
    python manage.py set_admin Tulip Tulip1234
    python manage.py set_admin --username Tulip --password Tulip1234
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Maakt een superuser aan of wijzigt gebruikersnaam + wachtwoord."

    def add_arguments(self, parser):
        parser.add_argument("username_pos", nargs="?", default=None)
        parser.add_argument("password_pos", nargs="?", default=None)
        parser.add_argument("--username", dest="username_opt", default=None)
        parser.add_argument("--password", dest="password_opt", default=None)
        parser.add_argument("--rename-from", default=None, help="Bestaande gebruikersnaam om te hernoemen (bijv. admin).")

    def handle(self, *args, **options):
        User = get_user_model()
        username = options["username_opt"] or options["username_pos"] or "Tulip"
        password = options["password_opt"] or options["password_pos"] or "Tulip1234"

        # Rename an existing account to the requested username when possible.
        source = None
        rename_from = options.get("rename_from")
        if rename_from:
            source = User.objects.filter(username=rename_from).first()
        if source is None:
            source = User.objects.filter(username=username).first()
        if source is None and username != "admin":
            source = User.objects.filter(username="admin").first()

        if source is not None and source.username != username:
            if User.objects.filter(username=username).exclude(pk=source.pk).exists():
                source = User.objects.get(username=username)
            else:
                source.username = username
                source.save(update_fields=["username"])

        user, created = User.objects.get_or_create(
            username=username,
            defaults={"is_staff": True, "is_superuser": True},
        )
        user.is_staff = True
        user.is_superuser = True
        user.set_password(password)
        user.save()

        # Remove a leftover 'admin' account if we renamed it.
        if username != "admin":
            User.objects.filter(username="admin").exclude(pk=user.pk).delete()

        self.stdout.write(
            self.style.SUCCESS(
                f"Superuser '{user.username}' klaar (wachtwoord ingesteld)."
            )
        )
