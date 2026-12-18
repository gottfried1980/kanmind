"""Admin registration for the Kanban models."""

from django.contrib import admin

from .models import Board, Comment, Task


@admin.register(Board)
class BoardAdmin(admin.ModelAdmin):
    """Board list with owner."""

    list_display = ["id", "title", "owner"]
    search_fields = ["title"]


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    """Task list with the most important fields."""

    list_display = ["id", "title", "board", "status", "priority", "due_date"]
    list_filter = ["status", "priority"]
    search_fields = ["title"]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    """Comment list with author and task."""

    list_display = ["id", "task", "author", "created_at"]
