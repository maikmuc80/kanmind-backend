from django.urls import reverse
from rest_framework import status

from kanban_app.models import Comment
from .base import KanbanTestCase


class CommentListCreateTests(KanbanTestCase):
    """GET and POST /api/tasks/{task_id}/comments/"""

    def url(self, task_id=None):
        return reverse('task-comments', args=[task_id or self.task.id])

    def test_list_returns_comments_with_author_name(self):
        self.login(self.owner)
        response = self.client.get(self.url())
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            set(response.data[0]), {'id', 'created_at', 'author', 'content'}
        )
        self.assertEqual(response.data[0]['author'], 'Member Test')

    def test_create_sets_author_from_login(self):
        self.login(self.owner)
        response = self.client.post(
            self.url(), {'content': 'Neu'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['author'], 'Owner Test')
        self.assertEqual(
            Comment.objects.get(pk=response.data['id']).task, self.task
        )

    def test_empty_content_is_400(self):
        self.login(self.member)
        for content in ('', '   '):
            response = self.client.post(
                self.url(), {'content': content}, format='json'
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_outsider_gets_403_and_unknown_task_404(self):
        self.login(self.outsider)
        self.assertEqual(
            self.client.get(self.url()).status_code, status.HTTP_403_FORBIDDEN
        )
        response = self.client.post(
            self.url(), {'content': 'x'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            self.client.get(self.url(9999)).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_requires_login(self):
        self.assertEqual(
            self.client.get(self.url()).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )


class CommentDeleteTests(KanbanTestCase):
    """DELETE /api/tasks/{task_id}/comments/{comment_id}/"""

    def url(self, task_id=None, comment_id=None):
        return reverse(
            'task-comment-delete',
            args=[task_id or self.task.id, comment_id or self.comment.id],
        )

    def test_author_may_delete(self):
        self.login(self.member)
        self.assertEqual(
            self.client.delete(self.url()).status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(Comment.objects.exists())

    def test_others_may_not_delete(self):
        self.login(self.owner)
        self.assertEqual(
            self.client.delete(self.url()).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_unknown_task_or_comment_is_404(self):
        self.login(self.member)
        self.assertEqual(
            self.client.delete(self.url(task_id=9999)).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(self.url(comment_id=9999)).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_str_names_author_and_task(self):
        self.assertEqual(str(self.comment), 'member@example.de on API-Doku')
