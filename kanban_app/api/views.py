from django.db.models import Q
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from kanban_app.models import Board
from .permissions import IsBoardOwnerOrMember
from .serializers import BoardDetailSerializer, BoardListSerializer, BoardUpdateSerializer


class BoardViewSet(viewsets.ModelViewSet):
    """List, create, read, update (PATCH) and delete boards."""
    queryset = Board.objects.all()
    serializer_class = BoardListSerializer
    permission_classes = [IsAuthenticated, IsBoardOwnerOrMember]
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        """List only the user's boards; single lookups see all, so 403 and 404 stay apart."""
        if self.action != 'list':
            return self.queryset
        user = self.request.user
        return self.queryset.filter(Q(owner=user) | Q(members=user)).distinct()

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return BoardDetailSerializer
        if self.action == 'partial_update':
            return BoardUpdateSerializer
        return self.serializer_class

    def perform_create(self, serializer):
        """The logged-in user becomes the owner."""
        serializer.save(owner=self.request.user)
