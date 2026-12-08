# Career Guidance and Information Portal

A responsive Flask and SQLite career guidance application for students. Students can register for an automatically generated Student ID, save a personal and academic profile, explore transparent rule-based career recommendations, select a career, and view or download a personalized career roadmap.

## Features

- Student ID and password registration/login; passwords are stored as secure hashes.
- Session-based authentication, CSRF protection on every form submission, and student-scoped database access.
- Editable student details and a complete profile summary shown before recommendations.
- Transparent rules-based recommendations with qualification, skills, courses, exams, higher education, jobs and career-growth guidance.
- Ten individual career information pages, learning resources and official admissions/recruitment links.
- Career-specific interactive roadmaps with back/next, step selection, zoom, fit-to-width and PDF download.
- Responsive navigation and dashboard for desktop and mobile.

## Requirements

- Python 3.9 or later
- `pip`

## Setup

Open this folder in VS Code using **File → Open Folder**. From a terminal in the project folder, run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate the virtual environment with:

```powershell
.\.venv\Scripts\Activate.ps1
```

The VS Code Run and Debug panel also includes a **Run Career Portal** launch configuration (select the `.venv` Python interpreter first).

Set a persistent secret key for sessions before launching the application. For example, on macOS/Linux:

```bash
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python app.py
```

On Windows PowerShell:

```powershell
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
python app.py
```

Open <http://127.0.0.1:5000>. On first run, the application creates `data/career_portal.db` and its tables automatically. The local development server binds to localhost. Do not enable Flask debug mode on a public server. In production, configure a persistent secret key, HTTPS, `COOKIE_SECURE=true`, and a production WSGI server.

### Optional configuration

- `SECRET_KEY`: persistent secret used to sign student sessions. A random key is generated if it is not set; sessions then expire when the application restarts.
- `DATABASE_PATH`: absolute path for the SQLite database. Defaults to `data/career_portal.db`.
- `COOKIE_SECURE=true`: require HTTPS for the session cookie.
- `FLASK_DEBUG=true`: enable Flask debug mode for local development only.
- `SMTP_HOST`, `SMTP_PORT` (default `587`), `SMTP_USERNAME`, `SMTP_PASSWORD` and `EMAIL_FROM`: configure a STARTTLS email service to enable one-time password-reset links.
- `PUBLIC_BASE_URL`: the trusted public application URL used in password-reset emails (for example, `https://careers.example.edu`). Reset links are not emailed until this is set.

## Student workflow

1. Register and save the generated Student ID.
2. Log in using that ID and password.
3. Enter educational, skills, interests and career preference details.
4. Review the complete student profile; edit it or continue.
5. Explore personalized recommendations and choose a preferred career.
6. Follow the dynamic career roadmap and download it as a PDF.

## Tests

Run the application tests from the project directory:

```bash
python -m unittest discover -s tests -v
```
