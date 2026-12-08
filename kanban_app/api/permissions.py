from rest_framework.permissions import BasePermission


def is_board_member(board, user):
    """True if the user owns the board or is one of its members."""
    return (
        board.owner_id == user.id or board.members.filter(pk=user.pk).exists()
    )


class IsBoardOwnerOrMember(BasePermission):
    """Owner and members may read and update; only the owner may delete."""

    def has_object_permission(self, request, view, obj):
        if request.method == 'DELETE':
            return obj.owner_id == request.user.id
        return is_board_member(obj, request.user)


class IsTaskBoardMember(BasePermission):
    """Board members may create and update tasks.

    Only the task creator or the board owner may delete a task.
    """

    def has_object_permission(self, request, view, obj):
        board = getattr(obj, 'board', obj)
        if request.method == 'DELETE':
            return request.user.id in (obj.created_by_id, board.owner_id)
        return is_board_member(board, request.user)


class IsCommentAuthor(BasePermission):
    """Only the author may delete a comment."""

    def has_object_permission(self, request, view, obj):
        return obj.author_id == request.user.id
