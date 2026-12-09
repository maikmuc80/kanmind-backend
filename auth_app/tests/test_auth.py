from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase


class RegistrationTests(APITestCase):
    """POST /api/registration/"""

    url = reverse('registration')

    def payload(self, **changes):
        data = {
            'fullname': 'Max Peter Mustermann',
            'email': 'Max@Example.de',
            'password': 'secret123',
            'repeated_password': 'secret123',
        }
        data.update(changes)
        return data

    def test_creates_user_and_returns_token(self):
        response = self.client.post(self.url, self.payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            set(response.data), {'token', 'fullname', 'email', 'user_id'}
        )
        user = User.objects.get(pk=response.data['user_id'])
        self.assertEqual(user.username, 'max@example.de')
        self.assertEqual(
            (user.first_name, user.last_name), ('Max', 'Peter Mustermann')
        )
        self.assertEqual(
            response.data['token'], Token.objects.get(user=user).key
        )

    def test_rejects_email_that_is_taken(self):
        User.objects.create_user('max@example.de', 'max@example.de', 'x')
        response = self.client.post(self.url, self.payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)

    def test_rejects_different_passwords(self):
        response = self.client.post(
            self.url, self.payload(repeated_password='other'), format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('repeated_password', response.data)

    def test_rejects_missing_fields(self):
        response = self.client.post(self.url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            set(response.data),
            {'fullname', 'email', 'password', 'repeated_password'},
        )


class LoginTests(APITestCase):
    """POST /api/login/"""

    url = reverse('login')

    def setUp(self):
        self.user = User.objects.create_user(
            'kevin@kovacsi.de',
            'kevin@kovacsi.de',
            'asdasdasd',
            first_name='Kevin',
            last_name='Kovacsi',
        )

    def test_returns_token_and_user_data(self):
        data = {'email': 'kevin@kovacsi.de', 'password': 'asdasdasd'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['fullname'], 'Kevin Kovacsi')
        self.assertEqual(response.data['user_id'], self.user.id)
        self.assertEqual(
            response.data['token'], Token.objects.get(user=self.user).key
        )

    def test_rejects_wrong_password(self):
        data = {'email': 'kevin@kovacsi.de', 'password': 'wrong'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class EmailCheckTests(APITestCase):
    """GET /api/email-check/?email=…"""

    url = reverse('email-check')

    def setUp(self):
        self.user = User.objects.create_user(
            'max@example.de',
            'max@example.de',
            'x',
            first_name='Max',
            last_name='Mustermann',
        )
        self.client.force_authenticate(self.user)

    def test_returns_user_for_known_email(self):
        response = self.client.get(self.url, {'email': 'MAX@example.de'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            {
                'id': self.user.id,
                'email': 'max@example.de',
                'fullname': 'Max Mustermann',
            },
        )

    def test_unknown_email_is_404(self):
        response = self.client.get(self.url, {'email': 'nobody@example.de'})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_missing_or_invalid_email_is_400(self):
        for params in ({}, {'email': 'no-email'}):
            response = self.client.get(self.url, params)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_requires_login(self):
        self.client.force_authenticate(None)
        response = self.client.get(self.url, {'email': 'max@example.de'})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


@override_settings(REGISTRATION_OPEN=False)
class RegistrationClosedTests(APITestCase):
    """POST /api/registration/ when the online demo switches it off."""

    def test_registration_is_403(self):
        data = {
            'fullname': 'A B',
            'email': 'a@b.de',
            'password': 'x',
            'repeated_password': 'x',
        }
        response = self.client.post(
            reverse('registration'), data, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(User.objects.exists())


class CreateGuestUserTests(TestCase):
    """python manage.py create_guest_user"""

    def test_creates_guest_once(self):
        call_command('create_guest_user', stdout=StringIO())
        output = StringIO()
        call_command('create_guest_user', stdout=output)
        self.assertIn('exists', output.getvalue())
        user = User.objects.get()
        self.assertEqual(user.username, 'kevin@kovacsi.de')
        self.assertEqual(
            (user.first_name, user.last_name), ('Kevin', 'Kovacsi')
        )
        self.assertTrue(user.check_password('asdasdasd'))


class StaleTokenTests(APITestCase):
    """An old token left in the browser must not block the login."""

    def test_login_ignores_invalid_token(self):
        User.objects.create_user('a@b.de', 'a@b.de', 'secret123')
        self.client.credentials(HTTP_AUTHORIZATION='Token invalid')
        data = {'email': 'a@b.de', 'password': 'secret123'}
        response = self.client.post(reverse('login'), data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
