from rest_framework.permissions import BasePermission


class IsBoardOwnerOrMember(BasePermission):
    """Owner and members may read and update a board; only the owner may delete it."""

    def has_object_permission(self, request, view, obj):
        is_owner = obj.owner_id == request.user.id
        if request.method == 'DELETE':
            return is_owner
        return is_owner or obj.members.filter(pk=request.user.pk).exists()
