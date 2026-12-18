"""Object permissions for boards and tasks."""

from rest_framework.permissions import BasePermission


def is_board_member(user, board):
    """True if the user owns the board or is one of its members."""
    return (
        board.owner_id == user.id or board.members.filter(id=user.id).exists()
    )


class IsBoardMemberOrOwner(BasePermission):
    """Board access for members; deleting a board is owner-only."""

    def has_object_permission(self, request, view, obj):
        """Check access to the object for the current request."""
        if request.method == "DELETE":
            return obj.owner_id == request.user.id
        return is_board_member(request.user, obj)


class IsTaskBoardMember(BasePermission):
    """Task access for board members; delete for creator or owner."""

    def has_object_permission(self, request, view, obj):
        """Check access to the object for the current request."""
        if request.method == "DELETE":
            return request.user.id in (obj.created_by_id, obj.board.owner_id)
        return is_board_member(request.user, obj.board)
