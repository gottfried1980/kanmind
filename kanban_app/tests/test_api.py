"""API tests for authentication, boards, tasks and comments."""

from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from kanban_app.models import Board, Task

PASSWORD = "sicher1234"


def registration_data(email, repeated=PASSWORD):
    """Return a registration payload for the given email."""
    return {
        "fullname": "Lena Hartmann",
        "email": email,
        "password": PASSWORD,
        "repeated_password": repeated,
    }


class AuthTests(APITestCase):
    """Registration and login."""

    def test_registration(self):
        res = self.client.post(
            "/api/registration/", registration_data("l@x.de")
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["fullname"], "Lena Hartmann")

    def test_login(self):
        self.client.post("/api/registration/", registration_data("l@x.de"))
        data = {"email": "l@x.de", "password": PASSWORD}
        res = self.client.post("/api/login/", data)
        self.assertEqual(res.status_code, 200)
        self.assertIn("token", res.data)

    def test_password_mismatch(self):
        data = registration_data("x@x.de", repeated="anders1234")
        res = self.client.post("/api/registration/", data)
        self.assertEqual(res.status_code, 400)

    def test_duplicate_email(self):
        self.client.post("/api/registration/", registration_data("d@x.de"))
        res = self.client.post(
            "/api/registration/", registration_data("d@x.de")
        )
        self.assertEqual(res.status_code, 400)

    def test_wrong_login(self):
        data = {"email": "no@x.de", "password": "x"}
        self.assertEqual(
            self.client.post("/api/login/", data).status_code, 400
        )


class KanbanTestBase(APITestCase):
    """Shared users and helpers for board and task tests."""

    def setUp(self):
        self.owner = self.make_user("o@x.de", "Jonas", "Petersen")
        self.member = self.make_user("m@x.de", "Mira", "Okafor")
        self.stranger = self.make_user("s@x.de", "", "")
        self.auth(self.owner)

    def make_user(self, email, first, last):
        return User.objects.create_user(
            email, email, PASSWORD, first_name=first, last_name=last
        )

    def auth(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def make_board(self):
        data = {"title": "Website-Relaunch", "members": [self.member.id]}
        res = self.client.post("/api/boards/", data, format="json")
        self.assertEqual(res.status_code, 201)
        return res.data["id"]

    def make_task(self, board_id, **extra):
        return Task.objects.create(
            board_id=board_id, title="Netzwerk", created_by=self.owner, **extra
        )


class BoardTests(KanbanTestBase):
    """Board list, detail, update and delete."""

    def test_requires_auth(self):
        self.client.credentials()
        self.assertEqual(self.client.get("/api/boards/").status_code, 401)

    def test_board_list_counts(self):
        board_id = self.make_board()
        self.make_task(board_id, priority="high")
        board = self.client.get("/api/boards/").data[0]
        self.assertEqual(board["member_count"], 2)
        self.assertEqual(board["tasks_high_prio_count"], 1)

    def test_board_detail(self):
        board_id = self.make_board()
        self.make_task(board_id)
        res = self.client.get(f"/api/boards/{board_id}/")
        self.assertEqual(len(res.data["tasks"]), 1)

    def test_stranger_cannot_see_board(self):
        board_id = self.make_board()
        self.auth(self.stranger)
        res = self.client.get(f"/api/boards/{board_id}/")
        self.assertEqual(res.status_code, 403)
        self.assertEqual(self.client.get("/api/boards/").data, [])

    def test_only_owner_deletes_board(self):
        url = f"/api/boards/{self.make_board()}/"
        self.auth(self.member)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.auth(self.owner)
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_patch_board_members(self):
        url = f"/api/boards/{self.make_board()}/"
        data = {"title": "Neu", "members": []}
        res = self.client.patch(url, data, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data["members_data"]), 1)


class TaskTests(KanbanTestBase):
    """Task create, update, delete and the two task lists."""

    def task_payload(self, board_id, assignee):
        return {
            "board": board_id,
            "title": "Startseite",
            "priority": "high",
            "assignee_id": assignee.id,
            "reviewer_id": self.owner.id,
        }

    def test_create_task(self):
        data = self.task_payload(self.make_board(), self.member)
        res = self.client.post("/api/tasks/", data, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["assignee"]["fullname"], "Mira Okafor")

    def test_assignee_must_be_member(self):
        data = self.task_payload(self.make_board(), self.stranger)
        res = self.client.post("/api/tasks/", data, format="json")
        self.assertEqual(res.status_code, 400)

    def test_stranger_cannot_create_task(self):
        board_id = self.make_board()
        self.auth(self.stranger)
        data = {"board": board_id, "title": "X"}
        res = self.client.post("/api/tasks/", data, format="json")
        self.assertEqual(res.status_code, 403)

    def test_task_cannot_change_board(self):
        task = self.make_task(self.make_board())
        other = Board.objects.create(title="Andere", owner=self.owner)
        url = f"/api/tasks/{task.id}/"
        res = self.client.patch(url, {"board": other.id}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_update_and_delete_task(self):
        url = f"/api/tasks/{self.make_task(self.make_board()).id}/"
        res = self.client.patch(url, {"status": "done"}, format="json")
        self.assertEqual(res.data["status"], "done")
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_assigned_and_reviewing(self):
        board_id = self.make_board()
        self.make_task(board_id, assignee=self.member, reviewer=self.owner)
        self.assertEqual(len(self.client.get("/api/tasks/reviewing/").data), 1)
        res = self.client.get("/api/tasks/assigned-to-me/")
        self.assertEqual(len(res.data), 0)


class CommentTests(KanbanTestBase):
    """Comment list, create and delete."""

    def setUp(self):
        super().setUp()
        self.task = self.make_task(self.make_board())
        self.url = f"/api/tasks/{self.task.id}/comments/"

    def test_create_and_list(self):
        res = self.client.post(self.url, {"content": "Passt so."})
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["author"], "Jonas Petersen")
        self.assertEqual(len(self.client.get(self.url).data), 1)

    def test_only_author_deletes(self):
        comment_id = self.client.post(self.url, {"content": "Hi"}).data["id"]
        self.auth(self.member)
        res = self.client.delete(f"{self.url}{comment_id}/")
        self.assertEqual(res.status_code, 403)
        self.auth(self.owner)
        res = self.client.delete(f"{self.url}{comment_id}/")
        self.assertEqual(res.status_code, 204)

    def test_stranger_cannot_read(self):
        self.auth(self.stranger)
        self.assertEqual(self.client.get(self.url).status_code, 403)


class EmailCheckTests(KanbanTestBase):
    """Email lookup."""

    def test_found_and_missing(self):
        res = self.client.get("/api/email-check/", {"email": "m@x.de"})
        self.assertEqual(res.data["fullname"], "Mira Okafor")
        res = self.client.get("/api/email-check/", {"email": "no@x.de"})
        self.assertEqual(res.status_code, 404)

    def test_missing_parameter(self):
        res = self.client.get("/api/email-check/")
        self.assertEqual(res.status_code, 400)


class SeedDemoTests(APITestCase):
    """Demo data command."""

    def test_seed_demo_is_idempotent(self):
        call_command("seed_demo", stdout=StringIO())
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Board.objects.count(), 3)
        self.assertEqual(str(Board.objects.first()), "Website-Relaunch Q2")
        task = Task.objects.get(title="SEO-Texte schreiben")
        self.assertEqual(str(task), "SEO-Texte schreiben")
        self.assertIn(" on ", str(task.comments.first()))
