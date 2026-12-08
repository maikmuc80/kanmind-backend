from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, mixins, viewsets
from rest_framework.permissions import IsAuthenticated

from kanban_app.models import Board, Comment, Task
from .permissions import (
    IsBoardOwnerOrMember,
    IsCommentAuthor,
    IsTaskBoardMember,
)
from .serializers import (
    BoardDetailSerializer,
    BoardListSerializer,
    BoardUpdateSerializer,
    CommentSerializer,
    TaskSerializer,
    TaskUpdateSerializer,
)


class BoardViewSet(viewsets.ModelViewSet):
    """List, create, read, update (PATCH) and delete boards."""

    queryset = Board.objects.all()
    serializer_class = BoardListSerializer
    permission_classes = [IsAuthenticated, IsBoardOwnerOrMember]
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        """List only the user's boards.

        Single lookups search all boards, so 403 and 404 stay apart.
        """
        if self.action != 'list':
            return self.queryset
        user = self.request.user
        return self.queryset.filter(Q(owner=user) | Q(members=user)).distinct()

    def get_serializer_class(self):
        """Detail and PATCH answer in their own format."""
        if self.action == 'retrieve':
            return BoardDetailSerializer
        if self.action == 'partial_update':
            return BoardUpdateSerializer
        return self.serializer_class

    def perform_create(self, serializer):
        """The logged-in user becomes the owner."""
        serializer.save(owner=self.request.user)


class TaskViewSet(
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Create (POST), update (PATCH) and delete tasks."""

    queryset = Task.objects.all()
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated, IsTaskBoardMember]
    http_method_names = ['post', 'patch', 'delete', 'options']

    def get_serializer_class(self):
        """PATCH answers without board and comments_count."""
        if self.action == 'partial_update':
            return TaskUpdateSerializer
        return self.serializer_class

    def create(self, request, *args, **kwargs):
        """Unknown board -> 404, not a member -> 403, then validate body."""
        board_id = request.data.get('board')
        if str(board_id).isdigit():
            board = get_object_or_404(Board, pk=board_id)
            self.check_object_permissions(request, board)
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        """The logged-in user is stored as the creator."""
        serializer.save(created_by=self.request.user)


class AssignedToMeView(generics.ListAPIView):
    """GET /api/tasks/assigned-to-me/ – tasks assigned to the user."""

    queryset = Task.objects.all()
    serializer_class = TaskSerializer

    def get_queryset(self):
        """Tasks with the logged-in user as assignee."""
        return self.queryset.filter(assignee=self.request.user)


class ReviewingView(generics.ListAPIView):
    """GET /api/tasks/reviewing/ – tasks where the user is the reviewer."""

    queryset = Task.objects.all()
    serializer_class = TaskSerializer

    def get_queryset(self):
        """Tasks with the logged-in user as reviewer."""
        return self.queryset.filter(reviewer=self.request.user)


class CommentListCreateView(generics.ListCreateAPIView):
    """GET and POST /api/tasks/{task_id}/comments/ for board members."""

    queryset = Comment.objects.all()
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated, IsTaskBoardMember]

    def initial(self, request, *args, **kwargs):
        """Load the task before the body is checked.

        Unknown task -> 404, not a board member -> 403.
        """
        super().initial(request, *args, **kwargs)
        self.task = get_object_or_404(Task, pk=self.kwargs['task_id'])
        self.check_object_permissions(request, self.task)

    def get_queryset(self):
        """Comments of the task loaded in initial()."""
        return self.queryset.filter(task=self.task)

    def perform_create(self, serializer):
        """Task comes from the URL, author from the login."""
        serializer.save(task=self.task, author=self.request.user)


class CommentDeleteView(generics.DestroyAPIView):
    """DELETE /api/tasks/{task_id}/comments/{comment_id}/ – only the author."""

    queryset = Comment.objects.all()
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated, IsCommentAuthor]
    lookup_url_kwarg = 'comment_id'

    def get_queryset(self):
        """Only comments of this task; a foreign comment id gives 404."""
        task = get_object_or_404(Task, pk=self.kwargs['task_id'])
        return self.queryset.filter(task=task)
