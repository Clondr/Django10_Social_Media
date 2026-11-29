# Django10 Social Media

[Русская версия](README.md)

Django10 Social Media is a social networking web application built with Python and Django. It includes user accounts and profiles, posts, comments and reactions, subscriptions, news, direct and group chats, friend requests, and notifications. The interface supports English, Russian, and Ukrainian.

> **Important:** This project is intended for development and demonstration. Its current Django settings are not production-safe. Review the “Before production” section before deploying it publicly.

## Features

- User registration, sign-in, and sign-out using Django's built-in authentication.
- User profiles with bios, avatars, roles, and notification preferences.
- Friend requests, friend lists, subscriptions, and user recommendations.
- A post feed with file attachments, comments, likes, and dislikes.
- A news section with create, edit, and delete workflows.
- Direct and group chats, participant management, and attachments.
- WebSocket routes for chats, notifications, and live post-reaction updates.
- Public cryptographic key exchange support and storage of encrypted message payloads in the chat model.
- English, Russian, and Ukrainian language selection; translation catalogs are in `locale/`.
- An HTML-template interface with CSS and JavaScript; static assets and user-uploaded media are stored separately.

## Technology

- Python and Django 6.0.6
- Django Channels and Daphne for ASGI and WebSockets
- SQLite as the configured default database
- Pillow and python-magic for image and file handling
- HTML, CSS, and JavaScript for the interface

Dependencies are listed in [`requirements.txt`](requirements.txt). `channels-redis` is among the installed dependencies, but the current configuration uses `InMemoryChannelLayer`, not Redis.

## Project structure

```text
.
├── core/                    # Django settings, root URLs, ASGI/WSGI, and validators
│   └── utils/
├── core_auth/               # Home page, registration, sign-in, and sign-out
├── core_profile/            # Profiles, friendships, requests, and notification settings
├── core_posts/              # Posts, comments, reactions, subscriptions, and news
├── core_messanger/          # Chats, messages, notifications, and WebSocket consumers
├── templates/               # Shared layout and application pages
│   ├── auth_system/
│   ├── core_messanger/
│   ├── core_posts/
│   ├── core_profile/
│   └── news/
├── static/                  # CSS and client-side JavaScript
├── locale/                  # Django translations: en, ru, and uk
├── media/                   # User-uploaded images and files (local data)
├── manage.py                # Django management commands
└── requirements.txt         # Python dependencies
```

### Django applications

| Application | Responsibility |
| --- | --- |
| `core` | Project configuration, top-level routing, ASGI/WSGI, and shared file validators. |
| `core_auth` | Home page and registration, sign-in, and sign-out flows. |
| `core_profile` | Profiles and avatars, friendships and friend requests, notifications, and notification preferences. |
| `core_posts` | Posts and attachments, comments and reactions, subscriptions, recommendations, and news. |
| `core_messanger` | Direct and group chats, messages and attachments, participant management, and WebSocket consumers. The directory name matches the existing source code. |

Routes are assembled in `core/urls.py`: home and authentication routes come from `core_auth`, posts and news are under `/posts/`, profiles under `/profile/`, and chats and notifications under `/messanger/`. The Django admin is at `/admin/`, and Django's language-switching endpoint is included at `/i18n/`.

The ASGI application in `core/asgi.py` enables WebSockets. Notification, chat, and reaction routes are declared in `core_messanger/routing.py`. Pages use the shared `templates/base.html` layout; styling and client-side behavior live in `static/`.

## Run locally

Python and `pip` must be installed. Run these commands from the repository root.

1. Create and activate a virtual environment:

   **Linux/macOS**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   **Windows (PowerShell)**
   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Create a local `settings.json` file in the project root. It is not tracked by Git and must contain the Django secret key:

   ```json
   {
     "secret_key": "replace-with-a-random-local-development-key"
   }
   ```

   The application reads `secret_key` from this file while loading settings. Do not publish a real key or use the example value as a production secret.

4. Apply the existing migrations and, optionally, create an administrator:

   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

5. Start the development server:

   ```bash
   python manage.py runserver
   ```

   Visit <http://127.0.0.1:8000/>.

When changing models during development, run `python manage.py makemigrations` followed by `python manage.py migrate`. The repository already contains application migrations; creating new ones is not normally required for the initial setup.

## Tests

Test modules are present in `core_posts/tests.py` and `core_profile/tests.py`. Run the Django test suite with:

```bash
python manage.py test
```

## Before production

Do not deploy the application publicly without additional hardening. The current `core/settings.py` has `DEBUG` enabled, uses SQLite, configures the WebSocket channel layer in process memory, and contains local/demo host and CSRF values. At a minimum, production deployment requires:

- disabling `DEBUG` and setting a strict `ALLOWED_HOSTS`;
- storing `SECRET_KEY` and other secrets in a secure environment, not in project files;
- configuring HTTPS, cookie and CSRF settings, static files, and uploaded media;
- selecting a production database and a shared Channels backend (such as Redis) when running multiple processes;
- following Django's official [deployment checklist](https://docs.djangoproject.com/en/6.0/howto/deployment/checklist/).
