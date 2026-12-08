from django.urls import reverse
from rest_framework import status

from kanban_app.models import Board, Task
from .base import KanbanTestCase


class BoardListCreateTests(KanbanTestCase):
    """GET and POST /api/boards/"""

    url = reverse('board-list')

    def test_list_shows_boards_of_owner_and_member_with_counters(self):
        for user in (self.owner, self.member):
            self.login(user)
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(
                response.data,
                [
                    {
                        'id': self.board.id,
                        'title': 'Projekt X',
                        'member_count': 1,
                        'ticket_count': 1,
                        'tasks_to_do_count': 1,
                        'tasks_high_prio_count': 1,
                        'owner_id': self.owner.id,
                    }
                ],
            )

    def test_list_hides_foreign_boards(self):
        self.login(self.outsider)
        response = self.client.get(self.url)
        self.assertEqual(response.data, [])

    def test_list_requires_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_makes_user_owner(self):
        self.login(self.outsider)
        data = {'title': 'Neu', 'members': [self.outsider.id, self.member.id]}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['owner_id'], self.outsider.id)
        self.assertEqual(response.data['member_count'], 2)
        self.assertEqual(response.data['ticket_count'], 0)

    def test_create_rejects_unknown_member(self):
        self.login(self.owner)
        response = self.client.post(
            self.url, {'title': 'Neu', 'members': [9999]}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class BoardDetailTests(KanbanTestCase):
    """GET, PATCH and DELETE /api/boards/{id}/"""

    def url(self, board_id=None):
        return reverse('board-detail', args=[board_id or self.board.id])

    def test_detail_contains_members_and_tasks(self):
        self.login(self.member)
        response = self.client.get(self.url())
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            set(response.data), {'id', 'title', 'owner_id', 'members', 'tasks'}
        )
        self.assertEqual(
            response.data['members'][0]['fullname'], 'Member Test'
        )
        task = response.data['tasks'][0]
        self.assertEqual(task['assignee']['id'], self.member.id)
        self.assertEqual(task['comments_count'], 1)
        self.assertNotIn('board', task)

    def test_detail_is_403_for_outsider_and_404_for_unknown(self):
        self.login(self.outsider)
        self.assertEqual(
            self.client.get(self.url()).status_code, status.HTTP_403_FORBIDDEN
        )
        self.assertEqual(
            self.client.get(self.url(9999)).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_patch_replaces_title_and_members(self):
        self.login(self.member)
        data = {'title': 'Changed title', 'members': [self.outsider.id]}
        response = self.client.patch(self.url(), data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            set(response.data), {'id', 'title', 'owner_data', 'members_data'}
        )
        self.assertEqual(response.data['owner_data']['id'], self.owner.id)
        self.assertEqual(
            [m['id'] for m in response.data['members_data']],
            [self.outsider.id],
        )

    def test_patch_is_403_for_outsider(self):
        self.login(self.outsider)
        response = self.client.patch(self.url(), {'title': 'x'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_put_is_not_allowed(self):
        self.login(self.owner)
        response = self.client.put(self.url(), {'title': 'x'}, format='json')
        self.assertEqual(
            response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
        )

    def test_only_owner_may_delete_and_tasks_go_with_it(self):
        self.login(self.member)
        self.assertEqual(
            self.client.delete(self.url()).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.login(self.owner)
        self.assertEqual(
            self.client.delete(self.url()).status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(Board.objects.exists())
        self.assertFalse(Task.objects.exists())

    def test_str_is_title(self):
        self.assertEqual(str(self.board), 'Projekt X')
