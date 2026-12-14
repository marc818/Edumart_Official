# EduMart Django API (migration scaffold)

This folder is the new Django backend scaffold for the existing Vue 3 + PostgreSQL EduMart application.
It is intentionally added alongside the existing Express backend. The existing backend has not been deleted or modified.

## Database preservation strategy

- The models in `edumart_api/models.py` map the existing tables (`students`, `admins`, `listings`, `verification_audit_logs`, `orders`, `catalog_items`).
- Every legacy model uses `managed = False`. Django migrations will **not** create, alter, or delete those tables.
- Existing IDs, rows, and password hashes stay in PostgreSQL.
- The first `migrate` command creates only Django's own auth/contenttypes/session tables.
- Do not run `flush`, drop/recreate the database, or change legacy model `managed` flags during this migration.

## Local setup (PowerShell)

From the project root:

```powershell
py -3 -m venv .venv-django
.\.venv-django\Scripts\Activate.ps1
py -m pip install -r BackendDjango\requirements.txt
Copy-Item BackendDjango\.env.example BackendDjango\.env
# Edit BackendDjango\.env with your actual PostgreSQL credentials.
py BackendDjango\manage.py check
py BackendDjango\manage.py migrate
py BackendDjango\manage.py runserver 8000
```

Django API base URL: `http://127.0.0.1:8000`.
The Vue frontend still points to the Express API until the frontend service layer is migrated. Do not change `VITE_API_URL` yet.

## Initial endpoints

- `GET /api/health/database/` — database connectivity check.
- `GET /api/auth/csrf/` — sets/returns CSRF token for cookie-based requests.
- `POST /api/auth/login/` — validates existing admin/student credentials and creates a server-side session.
- `GET /api/auth/me/` — resolves the current server-side session.
- `POST /api/auth/logout/` — clears the session.

The login verifier supports existing raw bcryptjs `$2a$`/`$2b$`/`$2y$` password hashes and Django hashes for future use. It does not reset or rewrite existing hashes.

## Migration status

This is the foundation, not the completed backend migration. The remaining Express API behavior must be ported and tested before switching the Vue app or retiring Express:

1. Student registration + private student-ID document upload.
2. Admin student list, document retrieval, decisions, and audit log.
3. Marketplace listings and listing moderation.
4. Catalog and profile endpoints.
5. Checkout creation with PayMongo (server-side price/stock checks).
6. Receipt/locker service integration and internal stock deduction.
7. Frontend conversion from identity headers to cookie sessions + CSRF.

Do not deploy this scaffold as the only backend until those endpoints are implemented and tested.
