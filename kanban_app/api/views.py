"""API views for boards, tasks and comments."""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from kanban_app.models import Board, Comment, Task

from .permissions import (
    IsBoardMemberOrOwner,
    IsTaskBoardMember,
    is_board_member,
)
from .serializers import (
    BoardDetailSerializer,
    BoardListSerializer,
    BoardUpdateSerializer,
    CommentSerializer,
    TaskSerializer,
)


class BoardListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/boards/ – boards the user owns or is a member of."""

    permission_classes = [IsAuthenticated]

    serializer_class = BoardListSerializer

    def get_queryset(self):
        """Return only objects visible to the current user."""
        user = self.request.user
        return Board.objects.filter(Q(owner=user) | Q(members=user)).distinct()


class BoardDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/boards/<id>/."""

    queryset = Board.objects.all()
    permission_classes = [IsAuthenticated, IsBoardMemberOrOwner]
    http_method_names = ["get", "patch", "delete"]

    def get_serializer_class(self):
        """Use the update serializer for PATCH, else the detail one."""
        if self.request.method == "PATCH":
            return BoardUpdateSerializer
        return BoardDetailSerializer


class TaskCreateView(generics.CreateAPIView):
    """POST /api/tasks/ – create a task on a board the user belongs to."""

    permission_classes = [IsAuthenticated]

    serializer_class = TaskSerializer

    def perform_create(self, serializer):
        """Save the new object with the request user attached."""
        board = serializer.validated_data["board"]
        if not is_board_member(self.request.user, board):
            raise PermissionDenied("You are not a member of this board.")
        serializer.save(created_by=self.request.user)


class TaskDetailView(generics.UpdateAPIView, generics.DestroyAPIView):
    """PATCH/DELETE /api/tasks/<id>/."""

    queryset = Task.objects.select_related("board")
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated, IsTaskBoardMember]
    http_method_names = ["patch", "delete"]


class AssignedToMeView(generics.ListAPIView):
    """GET /api/tasks/assigned-to-me/."""

    permission_classes = [IsAuthenticated]

    serializer_class = TaskSerializer

    def get_queryset(self):
        """Return only objects visible to the current user."""
        return Task.objects.filter(assignee=self.request.user)


class ReviewingView(generics.ListAPIView):
    """GET /api/tasks/reviewing/."""

    permission_classes = [IsAuthenticated]

    serializer_class = TaskSerializer

    def get_queryset(self):
        """Return only objects visible to the current user."""
        return Task.objects.filter(reviewer=self.request.user)


class TaskCommentMixin:
    """Resolve the task from the URL and check board membership."""

    def get_task(self):
        """Return the task from the URL or raise 404/403."""
        task = get_object_or_404(
            Task.objects.select_related("board"), pk=self.kwargs["task_id"]
        )
        if not is_board_member(self.request.user, task.board):
            raise PermissionDenied("You are not a member of this board.")
        return task


class CommentListCreateView(TaskCommentMixin, generics.ListCreateAPIView):
    """GET/POST /api/tasks/<task_id>/comments/."""

    permission_classes = [IsAuthenticated]

    serializer_class = CommentSerializer

    def get_queryset(self):
        """Return only objects visible to the current user."""
        return self.get_task().comments.select_related("author")

    def perform_create(self, serializer):
        """Save the new object with the request user attached."""
        serializer.save(task=self.get_task(), author=self.request.user)


class CommentDeleteView(TaskCommentMixin, generics.DestroyAPIView):
    """DELETE /api/tasks/<task_id>/comments/<comment_id>/ – author only."""

    permission_classes = [IsAuthenticated]

    def get_object(self):
        """Return the comment if the request user is its author."""
        task = self.get_task()
        comment = get_object_or_404(
            Comment, pk=self.kwargs["comment_id"], task=task
        )
        if comment.author_id != self.request.user.id:
            raise PermissionDenied("Only the author can delete this comment.")
        return comment
