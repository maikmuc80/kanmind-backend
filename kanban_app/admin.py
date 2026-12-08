from django.contrib import admin

from .models import Board, Comment, Task


class TaskInline(admin.TabularInline):
    """Shows the tasks of a board directly on the board page."""

    model = Task
    extra = 0
    fields = [
        'title',
        'status',
        'priority',
        'assignee',
        'reviewer',
        'due_date',
    ]


class CommentInline(admin.TabularInline):
    """Shows the comments of a task directly on the task page."""

    model = Comment
    extra = 0
    readonly_fields = ['created_at']


@admin.register(Board)
class BoardAdmin(admin.ModelAdmin):
    """Board list with owner, search and the tasks inline."""

    list_display = ['title', 'owner']
    search_fields = ['title', 'owner__email']
    filter_horizontal = ['members']
    inlines = [TaskInline]


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    """Task list with filters for status, priority and board."""

    list_display = [
        'title',
        'board',
        'status',
        'priority',
        'assignee',
        'reviewer',
        'due_date',
    ]
    list_filter = ['status', 'priority', 'board']
    search_fields = ['title', 'description']
    inlines = [CommentInline]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    """Comment list with search over content and author."""

    list_display = ['task', 'author', 'created_at']
    search_fields = ['content', 'author__email']
