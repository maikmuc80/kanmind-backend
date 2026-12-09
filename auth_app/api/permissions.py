from django.conf import settings
from rest_framework.permissions import BasePermission


class RegistrationOpen(BasePermission):
    """Registration can be switched off on the online demo."""

    message = 'Registration is disabled here. Please use the guest login.'

    def has_permission(self, request, view):
        """True unless REGISTRATION_OPEN=False is set."""
        return settings.REGISTRATION_OPEN
