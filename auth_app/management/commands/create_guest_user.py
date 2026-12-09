from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """python manage.py create_guest_user – runs on every container start."""

    help = 'Create the guest user of the frontend if it does not exist.'

    def handle(self, *args, **options):
        """Create the guest once; an existing guest stays untouched."""
        email = settings.GUEST_EMAIL
        first, _, last = settings.GUEST_FULLNAME.partition(' ')
        user, created = User.objects.get_or_create(
            username=email,
            defaults={'email': email, 'first_name': first, 'last_name': last},
        )
        if created:
            user.set_password(settings.GUEST_PASSWORD)
            user.save()
        self.stdout.write(
            f'Guest user {email}: {"created" if created else "exists"}'
        )
