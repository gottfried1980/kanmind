Gottfried Aumann

# KanMind Backend

REST API for **KanMind**, a Kanban board app (boards, tasks, comments),
built with Django and Django REST Framework.
This repository contains the backend only. The frontend is the official
[KanMind frontend](https://github.com/Developer-Akademie-Backendkurs/project.KanMind).

## Requirements

- Python 3.12 or newer
- pip

## Quick start

```bash
git clone https://github.com/gottfried1980/kanmind.git
cd kanmind
python -m venv env
# Windows:      env\Scripts\activate
# macOS/Linux:  source env/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

The API is now available at `http://127.0.0.1:8000/api/`.
The Django admin is at `http://127.0.0.1:8000/admin/`
(create a user with `python manage.py createsuperuser`).

## Demo data and guest login

```bash
python manage.py seed_demo
```

This creates a guest account, three demo users, three boards with tasks
and a comment. The command can be run more than once.

| Account | Email | Password |
|---|---|---|
| Guest | `gast@kanmind-demo.de` | `GastDemo2026` |

Enter these credentials as `GUEST_LOGIN` in the frontend file
`shared/js/config.js`. Use `--password <value>` to choose another password.

## Using the frontend

1. Start the backend as described above.
2. Open the frontend folder in VS Code and start it with Live Server
   (port 5500). CORS is allowed for `127.0.0.1:5500` and `localhost:5500`.
3. `API_BASE_URL` in `shared/js/config.js` must point to
   `http://127.0.0.1:8000/api/`.

## Authentication

Token authentication. Registration and login return a token; send it with
every other request:

```
Authorization: Token <your-token>
```

## Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/api/registration/` | Register (`fullname`, `email`, `password`, `repeated_password`) |
| POST | `/api/login/` | Log in (`email`, `password`) |
| GET | `/api/boards/` | Boards the user owns or is a member of |
| POST | `/api/boards/` | Create a board (`title`, `members`) |
| GET | `/api/boards/{board_id}/` | Board with members and tasks |
| PATCH | `/api/boards/{board_id}/` | Update title and/or members |
| DELETE | `/api/boards/{board_id}/` | Delete a board (owner only) |
| GET | `/api/email-check/?email=` | Look up a user by email |
| GET | `/api/tasks/assigned-to-me/` | Tasks assigned to the user |
| GET | `/api/tasks/reviewing/` | Tasks the user reviews |
| POST | `/api/tasks/` | Create a task |
| PATCH | `/api/tasks/{task_id}/` | Update a task |
| DELETE | `/api/tasks/{task_id}/` | Delete a task (creator or board owner) |
| GET | `/api/tasks/{task_id}/comments/` | List comments |
| POST | `/api/tasks/{task_id}/comments/` | Add a comment (`content`) |
| DELETE | `/api/tasks/{task_id}/comments/{comment_id}/` | Delete a comment (author only) |

Task status: `to-do`, `in-progress`, `review`, `done`.
Task priority: `low`, `medium`, `high`.

## Permissions

- Only authenticated users can use the API (except registration and login).
- Board, task and comment access is limited to the board owner and members.
- Assignee and reviewer must be members of the task's board.
- A task cannot be moved to another board.

## Project structure

```
core/         settings and central URL routing
auth_app/     registration, login, email check (api/ folder)
kanban_app/   boards, tasks, comments (models, admin, api/ folder, tests)
```

## Tests

```bash
python manage.py test
```

With coverage:

```bash
pip install coverage
coverage run manage.py test
coverage report
```

## Notes

- The SQLite database is not part of the repository; run `migrate` after cloning.
- Set `DJANGO_SECRET_KEY` as an environment variable for any deployment
  and set `DEBUG = False`.
