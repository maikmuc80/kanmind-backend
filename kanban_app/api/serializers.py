from django.contrib.auth.models import User
from rest_framework import serializers

from auth_app.api.serializers import UserSerializer, get_fullname
from kanban_app.models import Board, Comment, Task
from .permissions import is_board_member


class BoardTaskSerializer(serializers.ModelSerializer):
    """Task as shown inside a board, with nested assignee and reviewer."""

    assignee = UserSerializer(read_only=True)
    reviewer = UserSerializer(read_only=True)
    comments_count = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            'id',
            'title',
            'description',
            'status',
            'priority',
            'assignee',
            'reviewer',
            'due_date',
            'comments_count',
        ]

    def get_comments_count(self, obj):
        """Number of comments on the task."""
        return obj.comments.count()


class BoardListSerializer(serializers.ModelSerializer):
    """Board overview with counters; also used to create a board."""

    members = serializers.PrimaryKeyRelatedField(
        many=True, queryset=User.objects.all(), write_only=True
    )
    member_count = serializers.SerializerMethodField()
    ticket_count = serializers.SerializerMethodField()
    tasks_to_do_count = serializers.SerializerMethodField()
    tasks_high_prio_count = serializers.SerializerMethodField()

    class Meta:
        model = Board
        fields = [
            'id',
            'title',
            'members',
            'member_count',
            'ticket_count',
            'tasks_to_do_count',
            'tasks_high_prio_count',
            'owner_id',
        ]

    def get_member_count(self, obj):
        """Number of members; the owner only counts if added."""
        return obj.members.count()

    def get_ticket_count(self, obj):
        """Number of all tasks on the board."""
        return obj.tasks.count()

    def get_tasks_to_do_count(self, obj):
        """Number of tasks with status 'to-do'."""
        return obj.tasks.filter(status=Task.Status.TO_DO).count()

    def get_tasks_high_prio_count(self, obj):
        """Number of tasks with priority 'high'."""
        return obj.tasks.filter(priority=Task.Priority.HIGH).count()


class BoardDetailSerializer(serializers.ModelSerializer):
    """Single board with its members and all of its tasks."""

    members = UserSerializer(many=True, read_only=True)
    tasks = BoardTaskSerializer(many=True, read_only=True)

    class Meta:
        model = Board
        fields = ['id', 'title', 'owner_id', 'members', 'tasks']


class BoardUpdateSerializer(serializers.ModelSerializer):
    """Changes title and members; answers with full owner and member data."""

    members = serializers.PrimaryKeyRelatedField(
        many=True, queryset=User.objects.all(), write_only=True
    )
    owner_data = UserSerializer(source='owner', read_only=True)
    members_data = UserSerializer(source='members', many=True, read_only=True)

    class Meta:
        model = Board
        fields = ['id', 'title', 'members', 'owner_data', 'members_data']


class TaskSerializer(BoardTaskSerializer):
    """Task with board id; takes assignee_id and reviewer_id on write."""

    assignee_id = serializers.PrimaryKeyRelatedField(
        source='assignee',
        queryset=User.objects.all(),
        allow_null=True,
        required=False,
        write_only=True,
    )
    reviewer_id = serializers.PrimaryKeyRelatedField(
        source='reviewer',
        queryset=User.objects.all(),
        allow_null=True,
        required=False,
        write_only=True,
    )

    class Meta(BoardTaskSerializer.Meta):
        fields = [
            'id',
            'board',
            'title',
            'description',
            'status',
            'priority',
            'assignee',
            'assignee_id',
            'reviewer',
            'reviewer_id',
            'due_date',
            'comments_count',
        ]

    def validate(self, attrs):
        """Assignee and reviewer must belong to the task's board."""
        board = attrs.get('board') or self.instance.board
        for field in ('assignee', 'reviewer'):
            user = attrs.get(field)
            if user and not is_board_member(board, user):
                raise serializers.ValidationError(
                    {f'{field}_id': 'User is not a member of this board.'}
                )
        return attrs


class TaskUpdateSerializer(TaskSerializer):
    """PATCH: same as TaskSerializer, but the board can not be changed."""

    class Meta(TaskSerializer.Meta):
        fields = [
            'id',
            'title',
            'description',
            'status',
            'priority',
            'assignee',
            'assignee_id',
            'reviewer',
            'reviewer_id',
            'due_date',
        ]

    def validate(self, attrs):
        """Reject moving the task to another board.

        The frontend resends the same board id, which is allowed.
        """
        new_board = self.initial_data.get('board', self.instance.board_id)
        if str(new_board) != str(self.instance.board_id):
            raise serializers.ValidationError(
                {'board': 'The board of a task can not be changed.'}
            )
        return super().validate(attrs)


class CommentSerializer(serializers.ModelSerializer):
    """Comment with the author's name; task and author come from the view."""

    author = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ['id', 'created_at', 'author', 'content']

    def get_author(self, obj):
        """Full name of the comment author."""
        return get_fullname(obj.author)
