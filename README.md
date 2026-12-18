# KanMind Backend

Django-REST-Framework-API für das KanMind-Frontend (Kanban-Board).

## Setup (Windows)
```
python -m venv env
env\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo          # optional: Gast-Account + Demo-Boards
python manage.py runserver
```
API läuft dann unter `http://127.0.0.1:8000/api/`.

Gast-Login nach `seed_demo`: `gast@kanmind-demo.de` / `GastDemo2026` (in `shared/js/config.js` des Frontends als `GUEST_LOGIN` eintragen).

## Endpunkte
Alle außer Registrierung und Login brauchen den Header `Authorization: Token <token>`.

| Methode | Pfad | Zweck |
|---|---|---|
| POST | `/api/registration/` | Registrieren (`fullname`, `email`, `password`, `repeated_password`) |
| POST | `/api/login/` | Login (`email`, `password`) |
| GET | `/api/email-check/?email=` | User per E-Mail finden |
| GET, POST | `/api/boards/` | Eigene Boards / Board anlegen (`title`, `members`) |
| GET, PATCH, DELETE | `/api/boards/<id>/` | Board-Details, ändern, löschen (nur Owner) |
| POST | `/api/tasks/` | Task anlegen |
| PATCH, DELETE | `/api/tasks/<id>/` | Task ändern, löschen (Ersteller oder Board-Owner) |
| GET | `/api/tasks/assigned-to-me/` | Mir zugewiesene Tasks |
| GET | `/api/tasks/reviewing/` | Tasks, die ich reviewe |
| GET, POST | `/api/tasks/<id>/comments/` | Kommentare |
| DELETE | `/api/tasks/<id>/comments/<comment_id>/` | Kommentar löschen (nur Autor) |

Status: `to-do`, `in-progress`, `review`, `done`. Priorität: `low`, `medium`, `high`.

## Tests
```
python manage.py test
```
