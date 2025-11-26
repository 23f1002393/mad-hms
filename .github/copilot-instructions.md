<!-- Auto-generated guidance for AI coding agents working on this repo. -->
# copilot-instructions for mad-hms

These notes give the concrete, discoverable patterns and workflows that make an AI agent immediately productive in this repository.

- Project type: Flask web app (no frontend framework). Entry point: `app.py`.
- DB: SQLAlchemy 2.x (typed DeclarativeBase pattern) with a `scoped_session` called `db.session` (see `database.py`). Default DB URI: `sqlite:///test.db`.
- Auth: Session-based, Flask-Login. `login_manager` is defined in `routes/auth.py` and initialized in `app.py`.
- REST API: `flask_restful` resources live in `api/*.py` and are mounted in `app.py` (e.g. `/api/doctors`). Note: these resources use `request.form` for POSTs (form-encoded), not JSON.

Quick run and dev facts
- Run locally: `python app.py` (app creates DB tables on startup via `init_db(app)`).
- Python requirement: see `pyproject.toml` (requires Python >= 3.13). Dependencies listed there (Flask, flask-login, flask-restful, flask-sqlalchemy, etc.).
- SECRET_KEY: read from env `SECRET_KEY`, otherwise generated at startup in `app.py`.

Code and architecture notes (cite files)
- Application wiring: `app.py` registers blueprints from `routes/*.py` and registers `flask_restful` resources from `api/*.py`.
- Blueprints: use `router = Blueprint(..., url_prefix=...)` in `routes/*`. Example: `routes/patient.py` exposes `/patient/dashboard` and uses `@login_required`.
- DB model pattern: `database.Model` (DeclarativeBase) + typed `Mapped[...]` fields in `models.py`. Subclass user types use joined-table polymorphism: `User` base table and `Admin/Doctor/Patient` tables (each subclass maps to `user.id` FK and `polymorphic_identity`).
- Session usage: import `db.session` from `database` and run queries with SQLAlchemy 2.0 `select()` pattern, e.g. `db.session.execute(select(Doctor).offset(offset).limit(limit)).scalars().all()` (see `api/doctor.py`).

Patterns and gotchas (things to watch/verify)
- API vs browser behavior: API endpoints in `api/*.py` are decorated with `@login_required` (session auth). They expect a logged-in session rather than token auth.
- Form-encoded POSTs: API `post()` handlers often read from `request.form` (not `request.json`). Example: `api/department.py` expects `name` and `description` in `request.form` for creation.
- Inconsistent password hashing: initial DB seeding (in `database.py`) uses `generate_password_hash`, `api/doctor.py` uses `generate_password_hash`, but `routes/auth.py` registration stores `form.password.data` directly when creating a `Patient` — watch and standardize this before changing auth logic.
- SQLAlchemy boolean/filter mistake: some `where` clauses use Python `and` (e.g. `Appointment.patient_id == current_user.id and Appointment.date_time.date > datetime.now()` in `routes/patient.py`). This evaluates in Python (likely not what was intended). Prefer SQLAlchemy boolean ops (e.g. `and_()` or `&`) and compare column expressions correctly.
- Mixed return styles: endpoints sometimes `abort(...)`, sometimes return dicts and sometimes `redirect(...)` (notable in `api/doctor.py` where `post()` redirects to `auth.login`). Treat API routes as primarily JSON/HTTP API; check for unexpected redirects when writing or refactoring.

Files to inspect when editing behavior
- `app.py` — app boot, blueprint and API registration, SECRET_KEY logic
- `database.py` — engine, `db.session`, `init_db` and initial seeding
- `models.py` — data model shapes, relationships and polymorphism
- `routes/*.py` — blueprint-driven HTML endpoints and form handling
- `api/*.py` — REST resources, `request.form` usage, login requirements
- `templates/` — template locations for each blueprint (e.g. `templates/patient/register.html`, `templates/auth/login.html`)

Project constraints & UI conventions
- Do not add any new third-party libraries except packages in the Flask ecosystem already listed in `pyproject.toml` (for example: `flask`, `flask-login`, `flask-restful`, `flask-sqlalchemy`, etc.). Avoid introducing new CSS/JS frameworks or utilities unless explicitly approved.
- Use Jinja2 templates for all server-side HTML rendering. The root layout is `templates/base.html` — every other template should extend this layout (e.g. `{% extends 'base.html' %}`) and place content into the existing blocks. Do not generate standalone HTML that bypasses the base layout.
- Prefer the project's Bootstrap components and content wrappers (as provided via `base.html` / `static/` files) instead of authoring custom CSS or JS utilities for the same UI patterns. Reuse classes, containers, grid, and components already present in the base layout.
- When implementing UI or integration patterns, consult and utilize documentation and examples provided by the Context7 MCP server (when available) before inventing custom solutions; prefer the documented components, wrappers and examples.

Example Jinja pattern
Use the project's root layout `templates/base.html` as the canonical layout. Every page should extend it and render into its blocks. Example:

```html
{% raw %}{% extends 'base.html' %}

{% block content %}
	<div class="container">
		<h1>Page title</h1>
		<!-- page content -->
	</div>
{% endblock %}
{% endraw %}
```

How to make safe changes
- Run the app locally with `python app.py` to observe forms and session-based flows.
- When changing DB models: update `models.py` and ensure `init_db` runs in an app context (it is called on startup). The repo uses SQLite `test.db` by default.
- When modifying queries: prefer SQLAlchemy 2.0 select/where APIs and `db.session.get()` for simple PK lookups.

If you're unsure or need to change auth/DB behavior, ask about which behaviour to standardize (e.g., password hashing or API vs web responses). After edits, run the app and exercise the failing endpoint and check `test.db` content.

End — ask me what to expand or any unclear area you want more examples from the codebase.
