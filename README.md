# Countdown

A minimal, fast countdown timer web app built with **Python + FastAPI** and vanilla HTML/CSS/JS. It powers a protected main countdown board alongside instant, shareable personal countdown pages.

**Live Demo:** [https://countdown.santosh101.com.np/](https://countdown.santosh101.com.np/)

## Features

- **Live Countdowns**: Real-time Days / Hours / Minutes / Seconds display sorted by target date.
- **Fullscreen Card Mode**: Expand any individual countdown card to a distraction-free fullscreen display.
- **Light & Dark Theme**: Instant theme toggle persisted in `localStorage`.
- **Protected Main Board**: Password-authenticated `/manage` dashboard using `bcrypt` and signed `HttpOnly` (`SameSite=Strict`) session cookies.
- **Shareable Personal Countdowns**: One-click **Make your countdown** generates a unique `/{id}` space with its own `/{id}/manage` editor and inline-editable page title.
- **Zero Database Setup**: Lightweight JSON file storage (`events.json` and `data/<id>.json`).

## Screenshots

### Home Page
![Home Page](docs/screenshots/home.png)

### Fullscreen Event View
![Fullscreen Event View](docs/screenshots/fullscreen.png)

### Personal Countdown Manager
![Personal Countdown Manager](docs/screenshots/personal-manage.png)

## Tech Stack

- **Backend**: Python 3.12, FastAPI, Jinja2, `bcrypt`, `a2wsgi`
- **Frontend**: Vanilla HTML, CSS, and JavaScript
- **Hosting**: Uvicorn (local/VPS) or Phusion / LiteSpeed Passenger WSGI (cPanel / CloudLinux)

## Local Development

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

## cPanel / CloudLinux Deployment

This repository includes [passenger_wsgi.py](passenger_wsgi.py), which wraps the FastAPI ASGI app with `a2wsgi.ASGIMiddleware` (lazily initialized per worker PID for LiteSpeed/Phusion Passenger compatibility).

1. In cPanel **Setup Python App** (or via `cloudlinux-selector`), create a Python 3.12 application:
   - **Application root**: your domain directory
   - **Startup file**: `passenger_wsgi.py`
   - **Entry point**: `application`
2. Install dependencies from `requirements.txt`.
3. Restart the Python application.

## Configuration

| Variable | Description | Default |
| --- | --- | --- |
| `COUNTDOWN_PASSWORD_HASH` | Bcrypt hash for `/manage` admin login | `""` (required for `/manage` login) |
| `SESSION_SECRET` | Secret key used to sign session cookies | Auto-generated in `.session_secret` |

## Project Structure

```text
.
├── config.py              # Paths, password hash, and session secret loader
├── main.py                # FastAPI routes and JSON/session handlers
├── passenger_wsgi.py      # WSGI adapter for cPanel / Passenger
├── requirements.txt       # Python dependencies
├── events.json            # Main board events store
├── docs/screenshots/      # UI screenshots
└── templates/             # Jinja2 HTML templates
    ├── index.html
    ├── manage.html
    ├── user_manage.html
    └── user_view.html
```

