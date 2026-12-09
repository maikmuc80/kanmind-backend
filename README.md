# KanMind Backend

REST API for **KanMind**, a Kanban board app. Built with Django and Django REST Framework as a project of the Developer Akademie.

> Developed as part of the Developer Akademie GmbH advanced training program.

Live demo: **https://kanmind.maik-radke.de** (guest login or own test accounts; no email is sent, fictitious addresses work).

The frontend is **not** part of this repository. The original lives at
[Developer-Akademie-Backendkurs/project.KanMind](https://github.com/Developer-Akademie-Backendkurs/project.KanMind);
the version used for the live demo (with deployment files) is
[maikmuc80/kanmind-frontend](https://github.com/maikmuc80/kanmind-frontend).

## Tech stack

- Python 3.12 or newer (developed with 3.14)
- Django 6.1
- Django REST Framework 3.18 with token authentication
- django-cors-headers, python-dotenv
- gunicorn and WhiteNoise for production
- SQLite (created locally, never committed)

## Quick start

```bash
git clone https://github.com/maikmuc80/kanmind-backend.git
cd kanmind-backend

python3 -m venv env
source env/bin/activate          # Windows: env\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # Windows: copy .env.example .env
```

Open `.env` and set your own `SECRET_KEY`. You can generate one with:

```bash
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

Then create the database and start the server:

```bash
python manage.py migrate
python manage.py createsuperuser   # optional, for the admin at /admin/
python manage.py runserver
```

The API now runs at `http://127.0.0.1:8000/api/`.

### Guest user for the frontend

The frontend has a **Guest Log in** button that uses `kevin@kovacsi.de` / `asdasdasd`
(see `shared/js/config.js` in the frontend). Since the database is not in git,
create this user once after `migrate`:

```bash
python manage.py create_guest_user
```

The command does nothing if the guest already exists. For more test users simply register them
in the frontend; no email is sent, so fictitious addresses like `anna@example.com` work.

### Running the frontend

Clone the frontend into a separate folder and open its `index.html` with the
VS Code **Live Server** extension (port 5500). CORS is configured for
`http://127.0.0.1:5500` and `http://localhost:5500`.

## API endpoints

All endpoints except registration and login require the header
`Authorization: Token <token>`.

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| POST | `/api/registration/` | Create a user, returns token | open |
| POST | `/api/login/` | Log in with email and password, returns token | open |
| GET | `/api/email-check/?email=<email>` | Find a user by email | logged in |
| GET | `/api/boards/` | Boards the user owns or is a member of | logged in |
| POST | `/api/boards/` | Create a board, the user becomes owner | logged in |
| GET | `/api/boards/{id}/` | Board with members and tasks | owner or member |
| PATCH | `/api/boards/{id}/` | Change title and replace members | owner or member |
| DELETE | `/api/boards/{id}/` | Delete board with its tasks and comments | owner |
| GET | `/api/tasks/assigned-to-me/` | Tasks where the user is assignee | logged in |
| GET | `/api/tasks/reviewing/` | Tasks where the user is reviewer | logged in |
| POST | `/api/tasks/` | Create a task | board owner or member |
| PATCH | `/api/tasks/{id}/` | Update a task (board can not change) | board owner or member |
| DELETE | `/api/tasks/{id}/` | Delete a task | task creator or board owner |
| GET | `/api/tasks/{id}/comments/` | Comments of a task, oldest first | board owner or member |
| POST | `/api/tasks/{id}/comments/` | Add a comment | board owner or member |
| DELETE | `/api/tasks/{id}/comments/{comment_id}/` | Delete a comment | comment author |

Allowed values: `status` is one of `to-do`, `in-progress`, `review`, `done`;
`priority` is one of `low`, `medium`, `high`.

## Project structure

```
core/                Django project: settings, central URL routing
auth_app/            Registration, login, email check
  api/               serializers.py, views.py, urls.py, permissions.py
  management/        command create_guest_user
  tests/
kanban_app/          Boards, tasks, comments (models and admin)
  api/               serializers.py, views.py, urls.py, permissions.py
  tests/
postman/             Postman collection and environment
Dockerfile           production image (gunicorn, WhiteNoise)
.env.example         template for .env with the SECRET_KEY
```

## Things to know

- **Email is the login name.** On registration the email is stored as Django `username`, so the
  built-in `authenticate()` works with email and password. Emails are compared case-insensitively.
- **`fullname` is split.** `"Max Peter Mustermann"` is stored as `first_name="Max"` and
  `last_name="Peter Mustermann"` and joined again in every response.
- **The board owner is not automatically a member.** The owner can add themselves via `members`.
  `member_count` only counts `members`. For permissions the owner always counts as part of the board.
- **403 vs. 404.** A board, task or comment that does not exist returns 404; one the user may not
  access returns 403.
- **Changing a task's board is rejected (400).** Sending the same board id again is fine, because the
  frontend always includes it when editing a task.
- **Who created a task** is stored in `created_by`. It is not part of any response but decides who may
  delete the task.
- **Registration and login ignore the `Authorization` header**, so an old token left in the
  browser can not block a new login.
- **PUT is not allowed** on boards and tasks (405); use PATCH as described in the API documentation.

## Production / Docker

The `Dockerfile` builds a production image (gunicorn, WhiteNoise for the admin files).
On start it runs the migrations and creates the guest user (`python manage.py create_guest_user`).
Settings come from environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | – (required) | Django secret key |
| `DEBUG` | `True` | set `False` online |
| `ALLOWED_HOSTS` | empty | comma separated host names |
| `CSRF_TRUSTED_ORIGINS` | empty | e.g. `https://kanmind.example.com` (admin login over https) |
| `DATABASE_PATH` | `db.sqlite3` | the image uses `/data/db.sqlite3`, mount a volume there |
| `REGISTRATION_OPEN` | `True` | `False` returns 403 on `/api/registration/` |
| `GUEST_EMAIL`, `GUEST_PASSWORD`, `GUEST_FULLNAME` | frontend guest | guest user created on start |

The online demo serves frontend and API from one domain; see the deployment files in
[maikmuc80/kanmind-frontend](https://github.com/maikmuc80/kanmind-frontend).

## Tests

```bash
coverage run manage.py test
coverage report
```

49 tests cover all endpoints, status codes and permissions. Coverage is configured in `.coveragerc`.

Check the code style (PEP 8, 79 characters per line):

```bash
pip install pycodestyle
pycodestyle --max-line-length=79 --exclude=migrations auth_app kanban_app core
```

## Postman

Import both files from `postman/` into Postman:

- `KanMind.postman_collection.json` (49 requests with tests)
- `KanMind_local.postman_environment.json`

Select the environment **KanMind local**, start the server and run the whole collection
(**Run collection**). Keep the order: the first requests register two test users and log in the
guest; their tokens and the created ids are reused by all later requests. The guest user must exist
(see above). The last folder deletes the test board again.

## License

Own backend code by Maik Radke. The API specification and the frontend are provided by
Developer Akademie GmbH under the "Developer Akademie Learning License (Non-commercial)".
