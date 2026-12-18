"""Serializers for boards, tasks and comments."""

from django.contrib.auth.models import User
from rest_framework import serializers

from auth_app.api.serializers import UserShortSerializer, get_fullname
from kanban_app.models import Board, Comment, Task

from .permissions import is_board_member


class TaskSerializer(serializers.ModelSerializer):
    """Task with nested assignee/reviewer; accepts *_id fields on write."""

    assignee = UserShortSerializer(read_only=True)
    reviewer = UserShortSerializer(read_only=True)
    assignee_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source="assignee",
        write_only=True,
        required=False,
        allow_null=True,
    )
    reviewer_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source="reviewer",
        write_only=True,
        required=False,
        allow_null=True,
    )
    comments_count = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            "id",
            "board",
            "title",
            "description",
            "status",
            "priority",
            "assignee",
            "reviewer",
            "assignee_id",
            "reviewer_id",
            "due_date",
            "comments_count",
        ]

    def get_comments_count(self, obj):
        """Return the number of comments on the task."""
        return obj.comments.count()

    def validate_board(self, value):
        """Prevent moving an existing task to another board."""
        if self.instance and value != self.instance.board:
            raise serializers.ValidationError(
                "A task cannot be moved to another board."
            )
        return value

    def validate(self, data):
        """Require assignee and reviewer to be members of the board."""
        board = data.get("board") or self.instance.board
        for field in ("assignee", "reviewer"):
            user = data.get(field)
            if user is not None and not is_board_member(user, board):
                raise serializers.ValidationError(
                    {f"{field}_id": "User must be a member of the board."}
                )
        return data


class BoardTaskSerializer(TaskSerializer):
    """Task inside a board detail response (board id is implicit)."""

    class Meta(TaskSerializer.Meta):
        fields = [
            f
            for f in TaskSerializer.Meta.fields
            if f not in ("board", "assignee_id", "reviewer_id")
        ]


class BoardListSerializer(serializers.ModelSerializer):
    """Board overview with the counters shown on the boards page."""

    members = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), many=True, write_only=True, required=False
    )
    owner_id = serializers.IntegerField(read_only=True)
    member_count = serializers.SerializerMethodField()
    ticket_count = serializers.SerializerMethodField()
    tasks_to_do_count = serializers.SerializerMethodField()
    tasks_high_prio_count = serializers.SerializerMethodField()

    class Meta:
        model = Board
        fields = [
            "id",
            "title",
            "members",
            "member_count",
            "ticket_count",
            "tasks_to_do_count",
            "tasks_high_prio_count",
            "owner_id",
        ]

    def get_member_count(self, obj):
        """Return the number of board members."""
        return obj.members.count()

    def get_ticket_count(self, obj):
        """Return the number of tasks on the board."""
        return obj.tasks.count()

    def get_tasks_to_do_count(self, obj):
        """Return the number of tasks with status to-do."""
        return obj.tasks.filter(status=Task.Status.TO_DO).count()

    def get_tasks_high_prio_count(self, obj):
        """Return the number of high priority tasks."""
        return obj.tasks.filter(priority=Task.Priority.HIGH).count()

    def create(self, validated_data):
        """Create the board with the requester as owner and member."""
        members = validated_data.pop("members", [])
        owner = self.context["request"].user
        board = Board.objects.create(owner=owner, **validated_data)
        board.members.set({*members, owner})
        return board


class BoardDetailSerializer(serializers.ModelSerializer):
    """Full board with members and tasks."""

    owner_id = serializers.IntegerField(read_only=True)
    members = UserShortSerializer(many=True, read_only=True)
    tasks = BoardTaskSerializer(many=True, read_only=True)

    class Meta:
        model = Board
        fields = ["id", "title", "owner_id", "members", "tasks"]


class BoardUpdateSerializer(serializers.ModelSerializer):
    """PATCH a board: title and/or member list."""

    members = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), many=True, write_only=True, required=False
    )
    owner_data = UserShortSerializer(source="owner", read_only=True)
    members_data = UserShortSerializer(
        source="members", many=True, read_only=True
    )

    class Meta:
        model = Board
        fields = ["id", "title", "members", "owner_data", "members_data"]

    def update(self, instance, validated_data):
        """Update title and replace members (owner always stays)."""
        members = validated_data.pop("members", None)
        instance = super().update(instance, validated_data)
        if members is not None:
            instance.members.set({*members, instance.owner})
        return instance


class CommentSerializer(serializers.ModelSerializer):
    """Comment with the author's full name."""

    author = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ["id", "created_at", "author", "content"]
        read_only_fields = ["id", "created_at", "author"]

    def get_author(self, obj):
        """Return the author's full name."""
        return get_fullname(obj.author)
