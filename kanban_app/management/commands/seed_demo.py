"""Management command that creates demo data for the KanMind frontend."""

from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from kanban_app.models import Board, Comment, Task

GUEST = ("Gast Nutzer", "gast@kanmind-demo.de")
USERS = [
    ("Lena Hartmann", "lena.hartmann@kanmind-demo.de"),
    ("Jonas Petersen", "jonas.petersen@kanmind-demo.de"),
    ("Mira Okafor", "mira.okafor@kanmind-demo.de"),
]


class Command(BaseCommand):
    """Create a guest account, demo users, boards, tasks and a comment."""

    help = "Create a guest account and demo boards for the KanMind frontend."

    def add_arguments(self, parser):
        """Allow overriding the demo password."""
        parser.add_argument(
            "--password",
            default="GastDemo2026",
            help="Password for all demo accounts.",
        )

    def handle(self, *args, **options):
        """Create all demo data; safe to run more than once."""
        password = options["password"]
        guest = self.make_user(*GUEST, password)
        lena, jonas, mira = (self.make_user(*u, password) for u in USERS)
        self.seed_relaunch(guest, lena, jonas)
        self.seed_office(guest, mira)
        self.make_board("Sommerfest Planung", lena, [mira])
        self.stdout.write(
            self.style.SUCCESS(f"Demo data ready. Guest login: {GUEST[1]}")
        )

    def seed_relaunch(self, guest, lena, jonas):
        """Board 'Website-Relaunch Q2' with three tasks and a comment."""
        board = self.make_board("Website-Relaunch Q2", guest, [lena, jonas])
        tasks = [
            ("Startseite gestalten", "in-progress", "high", guest, lena, 3),
            ("Kontaktformular testen", "to-do", "medium", jonas, guest, 7),
            ("SEO-Texte schreiben", "review", "low", guest, jonas, 5),
        ]
        created = [self.make_task(board, *task) for task in tasks]
        Comment.objects.get_or_create(
            task=created[-1], author=jonas, content="Texte sehen gut aus."
        )

    def seed_office(self, guest, mira):
        """Board 'Büroumzug Hamburg' with two tasks."""
        board = self.make_board("Büroumzug Hamburg", guest, [mira])
        tasks = [
            ("Umzugsfirma beauftragen", "done", "high", guest, mira, -2),
            ("Netzwerk im neuen Büro", "to-do", "high", mira, guest, 10),
        ]
        for task in tasks:
            self.make_task(board, *task)

    def make_user(self, fullname, email, password):
        """Get or create a user with the given full name and email."""
        first, _, last = fullname.partition(" ")
        user, created = User.objects.get_or_create(
            username=email,
            defaults={"email": email, "first_name": first, "last_name": last},
        )
        if created:
            user.set_password(password)
            user.save()
        return user

    def make_board(self, title, owner, members):
        """Get or create a board and set its members (owner included)."""
        board, _ = Board.objects.get_or_create(title=title, owner=owner)
        board.members.set({owner, *members})
        return board

    def make_task(
        self, board, title, status, priority, assignee, reviewer, due_in_days
    ):
        """Get or create a task due in the given number of days."""
        task, _ = Task.objects.get_or_create(
            board=board,
            title=title,
            defaults={
                "status": status,
                "priority": priority,
                "assignee": assignee,
                "reviewer": reviewer,
                "created_by": board.owner,
                "due_date": date.today() + timedelta(days=due_in_days),
            },
        )
        return task
