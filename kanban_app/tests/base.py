import datetime

from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from kanban_app.models import Board, Comment, Task


def make_user(name):
    """Create a user with email as username, like the registration."""
    email = f'{name.lower()}@example.de'
    return User.objects.create_user(
        email, email, 'secret123', first_name=name, last_name='Test'
    )


class KanbanTestCase(APITestCase):
    """Owner, member, outsider and a board with one task and one comment."""

    def setUp(self):
        self.owner = make_user('Owner')
        self.member = make_user('Member')
        self.outsider = make_user('Outsider')
        self.board = Board.objects.create(title='Projekt X', owner=self.owner)
        self.board.members.add(self.member)
        self.task = Task.objects.create(
            board=self.board,
            title='API-Doku',
            status='to-do',
            priority='high',
            assignee=self.member,
            reviewer=self.owner,
            created_by=self.member,
            due_date=datetime.date(2026, 12, 31),
        )
        self.comment = Comment.objects.create(
            task=self.task, author=self.member, content='Hallo'
        )

    def login(self, user):
        """Send all following requests as this user (None = logged out)."""
        self.client.force_authenticate(user)
