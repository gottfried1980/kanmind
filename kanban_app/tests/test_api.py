from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from kanban_app.models import Board, Task


class AuthTests(APITestCase):
    def test_registration_and_login(self):
        data = {"fullname": "Lena Hartmann", "email": "lena@example.org", "password": "sicher1234", "repeated_password": "sicher1234"}
        res = self.client.post("/api/registration/", data)
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["fullname"], "Lena Hartmann")
        res = self.client.post("/api/login/", {"email": "lena@example.org", "password": "sicher1234"})
        self.assertEqual(res.status_code, 200)
        self.assertIn("token", res.data)

    def test_password_mismatch(self):
        data = {"fullname": "X Y", "email": "x@example.org", "password": "sicher1234", "repeated_password": "anders1234"}
        self.assertEqual(self.client.post("/api/registration/", data).status_code, 400)

    def test_wrong_login(self):
        self.assertEqual(self.client.post("/api/login/", {"email": "no@example.org", "password": "x"}).status_code, 400)


class KanbanTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user("o@example.org", "o@example.org", "pw123456", first_name="Jonas", last_name="Petersen")
        self.member = User.objects.create_user("m@example.org", "m@example.org", "pw123456", first_name="Mira", last_name="Okafor")
        self.stranger = User.objects.create_user("s@example.org", "s@example.org", "pw123456")
        self.auth(self.owner)

    def auth(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def make_board(self):
        res = self.client.post("/api/boards/", {"title": "Website-Relaunch", "members": [self.member.id]}, format="json")
        self.assertEqual(res.status_code, 201)
        return res.data["id"]

    def test_requires_auth(self):
        self.client.credentials()
        self.assertEqual(self.client.get("/api/boards/").status_code, 401)

    def test_board_flow(self):
        board_id = self.make_board()
        res = self.client.get("/api/boards/")
        self.assertEqual(res.data[0]["member_count"], 2)
        task = {"board": board_id, "title": "Startseite", "status": "to-do", "priority": "high",
                "assignee_id": self.member.id, "reviewer_id": self.owner.id, "due_date": "2027-01-15"}
        res = self.client.post("/api/tasks/", task, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["assignee"]["fullname"], "Mira Okafor")
        res = self.client.get("/api/boards/")
        self.assertEqual(res.data[0]["tasks_high_prio_count"], 1)
        res = self.client.get(f"/api/boards/{board_id}/")
        self.assertEqual(len(res.data["tasks"]), 1)

    def test_stranger_cannot_see_board(self):
        board_id = self.make_board()
        self.auth(self.stranger)
        self.assertEqual(self.client.get(f"/api/boards/{board_id}/").status_code, 403)
        self.assertEqual(self.client.get("/api/boards/").data, [])

    def test_only_owner_deletes_board(self):
        board_id = self.make_board()
        self.auth(self.member)
        self.assertEqual(self.client.delete(f"/api/boards/{board_id}/").status_code, 403)
        self.auth(self.owner)
        self.assertEqual(self.client.delete(f"/api/boards/{board_id}/").status_code, 204)

    def test_assignee_must_be_member(self):
        board_id = self.make_board()
        res = self.client.post("/api/tasks/", {"board": board_id, "title": "X", "assignee_id": self.stranger.id}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_assigned_reviewing_and_comments(self):
        board = Board.objects.create(title="Büroumzug", owner=self.owner)
        board.members.set([self.owner, self.member])
        task = Task.objects.create(board=board, title="Netzwerk", assignee=self.member, reviewer=self.owner, created_by=self.owner)
        self.assertEqual(len(self.client.get("/api/tasks/reviewing/").data), 1)
        self.assertEqual(len(self.client.get("/api/tasks/assigned-to-me/").data), 0)
        res = self.client.post(f"/api/tasks/{task.id}/comments/", {"content": "Passt so."})
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["author"], "Jonas Petersen")
        comment_id = res.data["id"]
        self.auth(self.member)
        self.assertEqual(self.client.delete(f"/api/tasks/{task.id}/comments/{comment_id}/").status_code, 403)
        res = self.client.patch(f"/api/tasks/{task.id}/", {"status": "done"}, format="json")
        self.assertEqual(res.data["status"], "done")

    def test_email_check(self):
        res = self.client.get("/api/email-check/", {"email": "m@example.org"})
        self.assertEqual(res.data["fullname"], "Mira Okafor")
        self.assertEqual(self.client.get("/api/email-check/", {"email": "none@example.org"}).status_code, 404)
