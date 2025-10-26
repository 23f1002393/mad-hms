<!-- MAD-HMS: Guidance for AI coding agents (compact, actionable) -->

# Copilot instructions for MAD-HMS

This repository is a small Flask-based Hospital Management System (HMS). The goal of these instructions is to help AI coding agents be immediately productive by describing the project's structure, important conventions, and concrete examples.

- Project layout (key files)
  - `app.py` — Flask app factory-like module: registers blueprints, config, and REST resources (Flask-RESTful). Use this file to see routes and API wiring.
  - `database.py` — SQLAlchemy Declarative base, scoped session and `init_db(app)` which boots the DB and seeds an admin user & roles.
  - `models.py` — All ORM models live here. Note polymorphic User subclasses (`Doctor`, `Patient`) and a many-to-many `user_role` association table.
  - `api/*.py` — API resources for REST endpoints (`api/login.py`, `api/doctor.py`, `api/patient.py`) using `db_session` from `database.py`.
  - `routes/*.py` — Standard Flask blueprints for UI pages (auth, admin, doctor, patient) which render templates in `templates/`.

- Big-picture architecture and data flow
  - Single-process Flask app using SQLAlchemy ORM (DeclarativeBase) with a global `db_session` (scoped_session). Web UI blueprints render templates and link to REST endpoints implemented with Flask-RESTful.
  - Authentication is minimal: login is handled in `api/login.py` and stores `session['current_user']` with `{name, email}`. Roles are represented in `models.Role` and the `user_role` table.
  - `init_db(app)` in `database.py` creates tables and seeds roles and an admin user if missing. The app config uses `SQLALCHEMY_DATABASE_URI: sqlite:///test.db` by default (see `app.py`).

- Conventions and important patterns (project-specific)
  - Single-file models: all SQLAlchemy models are in `models.py` and extend `Model` from `database.py`. Use mapped typing (`Mapped[...]`, `mapped_column`) where present.
  - Polymorphic inheritance for User types: `User` is polymorphic and `Doctor`/`Patient` use `polymorphic_identity` strings. Queries often select `Doctor` or `Patient` directly.
  - DB session usage: use `db_session` (scoped_session) imported from `database.py`. Prefer `db_session.execute(select(...)).scalars().all()` or `db_session.get(Model, id)` rounding patterns used in `api/`.
  - Seeding logic and DB creation happens in `init_db`. Avoid duplicating table creation elsewhere.
  - Passwords use Werkzeug security helpers (`generate_password_hash`, `check_password_hash`). Follow the same functions when adding auth logic.
  - Templates and blueprints: blueprint `router` objects are exported in `routes/*.py` and registered in `app.py` (e.g., `app.register_blueprint(auth_bp)`). URL prefixes match blueprint names (e.g., `/auth/login`).

- Integration points & external dependencies
  - SQLite DB file `test.db` (local). `pyproject.toml` lists `flask`, `flask-restful`, `flask-security-too`, `flask-sqlalchemy`. Local environment likely expects Python >= 3.13.
  - No external services configured (no external APIs). Session-based auth uses Flask sessions (server-side cookie). Keep changes local and stateful in `test.db` unless adding migrations.

- Developer workflows and useful commands (discovered from code)
  - Run the app locally: set PYTHONPATH if needed and run `python app.py` (app runs via `app.run()` in `app.py`).
  - Database: `init_db(app)` is invoked on app startup; resetting DB requires removing `test.db` and restarting the app.
  - Seeded admin: after startup, an admin user `admin@hms.com` with password `admin_password` (hashed in DB) is created if missing.

- Concrete examples for common tasks
  - Add a new API resource: create `api/myresource.py` subclassing `flask_restful.Resource`, import `db_session` and register in `app.py` with `api.add_resource(MyResource, '/api/myresource')`.
  - Query pattern: use `db_session.execute(select(Doctor)).scalars().all()` or `db_session.get(Patient, id)` to match the existing codebase patterns.
  - Create a user with role: add the model instance, commit, then insert into `user_role` association table using `insert(user_role).values(user_id=..., role_id=...)` as seen in `api/patient.py`.

- Safety notes for editing
  - Keep models centralized in `models.py` to avoid divergence. If adding migrations, introduce a migration tool rather than changing `init_db` seeding behavior.
  - The code currently uses `app.run()` in `app.py` for dev; don't change to production servers in small edits without updating README and run instructions.

- Files to inspect when making changes
  - `app.py`, `database.py`, `models.py`, `api/*.py`, `routes/*.py`, `templates/`.

If anything here is unclear or you want extra examples (unit tests, CI, or a small feature implemented end-to-end), tell me which area and I'll iterate.
