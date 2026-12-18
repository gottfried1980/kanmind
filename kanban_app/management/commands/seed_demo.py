from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from kanban_app.models import Board, Comment, Task

GUEST_EMAIL = "gast@kanmind-demo.de"
USERS = [
    ("Lena Hartmann", "lena.hartmann@kanmind-demo.de"),
    ("Jonas Petersen", "jonas.petersen@kanmind-demo.de"),
    ("Mira Okafor", "mira.okafor@kanmind-demo.de"),
]


class Command(BaseCommand):
    help = "Create a guest account and demo boards for the KanMind frontend."

    def add_arguments(self, parser):
        parser.add_argument("--password", default="GastDemo2026", help="Password for all demo accounts.")

    def handle(self, *args, **options):
        password = options["password"]
        guest = self.make_user("Gast Nutzer", GUEST_EMAIL, password)
        lena, jonas, mira = (self.make_user(n, e, password) for n, e in USERS)
        today = date.today()

        relaunch = self.make_board("Website-Relaunch Q2", guest, [lena, jonas])
        self.make_task(relaunch, "Startseite neu gestalten", "Wireframes umsetzen", "in-progress", "high", guest, lena, today + timedelta(days=3))
        self.make_task(relaunch, "Kontaktformular testen", "Validierung und Versand prüfen", "to-do", "medium", jonas, guest, today + timedelta(days=7))
        task = self.make_task(relaunch, "SEO-Texte schreiben", "Meta-Descriptions für alle Seiten", "review", "low", guest, jonas, today + timedelta(days=5))
        Comment.objects.get_or_create(task=task, author=jonas, content="Texte sehen gut aus, nur die Länge prüfen.")

        office = self.make_board("Büroumzug Hamburg", guest, [mira])
        self.make_task(office, "Umzugsfirma beauftragen", "Drei Angebote vergleichen", "done", "high", guest, mira, today - timedelta(days=2))
        self.make_task(office, "Netzwerk im neuen Büro einrichten", "", "to-do", "high", mira, guest, today + timedelta(days=10))

        self.make_board("Sommerfest Planung", lena, [mira])  # guest is not a member
        self.stdout.write(self.style.SUCCESS(f"Demo data ready. Guest login: {GUEST_EMAIL}"))

    def make_user(self, fullname, email, password):
        first, _, last = fullname.partition(" ")
        user, created = User.objects.get_or_create(
            username=email, defaults={"email": email, "first_name": first, "last_name": last}
        )
        if created:
            user.set_password(password)
            user.save()
        return user

    def make_board(self, title, owner, members):
        board, _ = Board.objects.get_or_create(title=title, owner=owner)
        board.members.set({owner, *members})
        return board

    def make_task(self, board, title, description, status, priority, assignee, reviewer, due):
        task, _ = Task.objects.get_or_create(
            board=board, title=title,
            defaults=dict(description=description, status=status, priority=priority,
                          assignee=assignee, reviewer=reviewer, created_by=board.owner, due_date=due),
        )
        return task
