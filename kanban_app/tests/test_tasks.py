from django.urls import reverse
from rest_framework import status

from kanban_app.models import Task
from .base import KanbanTestCase


class TaskCreateTests(KanbanTestCase):
    """POST /api/tasks/"""

    url = reverse('task-list')

    def payload(self, **changes):
        data = {
            'board': self.board.id,
            'title': 'Code-Review',
            'description': '',
            'status': 'review',
            'priority': 'medium',
            'assignee_id': self.member.id,
            'reviewer_id': None,
            'due_date': '2026-12-31',
        }
        data.update(changes)
        return data

    def test_member_creates_task_and_becomes_creator(self):
        self.login(self.member)
        response = self.client.post(self.url, self.payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['board'], self.board.id)
        self.assertEqual(response.data['assignee']['id'], self.member.id)
        self.assertIsNone(response.data['reviewer'])
        self.assertEqual(response.data['comments_count'], 0)
        self.assertEqual(
            Task.objects.get(pk=response.data['id']).created_by, self.member
        )

    def test_invalid_values_are_400(self):
        self.login(self.owner)
        for changes in (
            {'status': 'erledigt'},
            {'priority': 'urgent'},
            {'title': ''},
            {'due_date': None},
            {'board': None},
        ):
            response = self.client.post(
                self.url, self.payload(**changes), format='json'
            )
            self.assertEqual(
                response.status_code, status.HTTP_400_BAD_REQUEST, changes
            )

    def test_assignee_and_reviewer_must_be_board_members(self):
        self.login(self.owner)
        for field in ('assignee_id', 'reviewer_id'):
            response = self.client.post(
                self.url,
                self.payload(**{field: self.outsider.id}),
                format='json',
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn(field, response.data)

    def test_unknown_board_is_404_and_foreign_board_is_403(self):
        self.login(self.outsider)
        response = self.client.post(
            self.url, self.payload(board=9999), format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        response = self.client.post(self.url, self.payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class TaskUpdateDeleteTests(KanbanTestCase):
    """PATCH and DELETE /api/tasks/{id}/"""

    def url(self, task_id=None):
        return reverse('task-detail', args=[task_id or self.task.id])

    def test_patch_changes_fields_and_hides_board(self):
        self.login(self.owner)
        data = {
            'title': 'Fertig',
            'status': 'done',
            'reviewer_id': self.member.id,
        }
        response = self.client.patch(self.url(), data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'done')
        self.assertEqual(response.data['reviewer']['id'], self.member.id)
        self.assertNotIn('board', response.data)
        self.assertNotIn('comments_count', response.data)

    def test_patch_accepts_same_board_but_rejects_other_board(self):
        self.login(self.owner)
        same = self.client.patch(
            self.url(), {'board': self.board.id}, format='json'
        )
        self.assertEqual(same.status_code, status.HTTP_200_OK)
        other = self.client.patch(self.url(), {'board': 9999}, format='json')
        self.assertEqual(other.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_rejects_assignee_outside_board(self):
        self.login(self.owner)
        response = self.client.patch(
            self.url(), {'assignee_id': self.outsider.id}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_is_403_for_outsider_and_404_for_unknown(self):
        self.login(self.outsider)
        self.assertEqual(
            self.client.patch(self.url(), {}, format='json').status_code, 403
        )
        self.assertEqual(
            self.client.patch(self.url(9999), {}, format='json').status_code,
            404,
        )

    def test_creator_may_delete(self):
        self.login(self.member)
        self.assertEqual(
            self.client.delete(self.url()).status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_board_owner_may_delete(self):
        self.login(self.owner)
        self.assertEqual(
            self.client.delete(self.url()).status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_other_member_may_not_delete(self):
        self.task.created_by = self.owner
        self.task.save()
        self.board.owner = self.outsider
        self.board.save()
        self.login(self.member)
        self.assertEqual(
            self.client.delete(self.url()).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_str_is_title(self):
        self.assertEqual(str(self.task), 'API-Doku')


class TaskListTests(KanbanTestCase):
    """GET /api/tasks/assigned-to-me/ and /api/tasks/reviewing/"""

    def test_assigned_to_me_lists_only_own_tasks(self):
        self.login(self.member)
        response = self.client.get(reverse('tasks-assigned-to-me'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([t['id'] for t in response.data], [self.task.id])
        self.assertEqual(response.data[0]['board'], self.board.id)
        self.login(self.owner)
        self.assertEqual(
            self.client.get(reverse('tasks-assigned-to-me')).data, []
        )

    def test_reviewing_lists_only_own_reviews(self):
        self.login(self.owner)
        response = self.client.get(reverse('tasks-reviewing'))
        self.assertEqual([t['id'] for t in response.data], [self.task.id])
        self.login(self.member)
        self.assertEqual(self.client.get(reverse('tasks-reviewing')).data, [])

    def test_lists_require_login(self):
        for name in ('tasks-assigned-to-me', 'tasks-reviewing'):
            self.assertEqual(
                self.client.get(reverse(name)).status_code,
                status.HTTP_401_UNAUTHORIZED,
            )
