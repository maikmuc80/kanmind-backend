from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .permissions import RegistrationOpen
from .serializers import (
    EmailQuerySerializer,
    LoginSerializer,
    RegistrationSerializer,
    UserSerializer,
    get_fullname,
)


def auth_response(user):
    """Token plus user data, returned by registration and login."""
    token, _ = Token.objects.get_or_create(user=user)
    return {
        'token': token.key,
        'fullname': get_fullname(user),
        'email': user.email,
        'user_id': user.id,
    }


class RegistrationView(APIView):
    """POST /api/registration/ – open unless switched off online."""

    authentication_classes = []
    permission_classes = [RegistrationOpen]

    def post(self, request):
        """Validate the data, create the user and return a token."""
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(auth_response(user), status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """POST /api/login/ – open to everyone."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Check email and password and return the token."""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(auth_response(serializer.validated_data['user']))


class EmailCheckView(APIView):
    """GET /api/email-check/?email=… – returns the user behind an email."""

    def get(self, request):
        """Return id, email and full name of the matching user."""
        serializer = EmailQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        user = get_object_or_404(
            User, email__iexact=serializer.validated_data['email']
        )
        return Response(UserSerializer(user).data)
