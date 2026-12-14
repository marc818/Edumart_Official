# EduMart backend migration review

## Inspected source

The uploaded project contains a Vue 3 + Vite + Pinia frontend, an Express 5 API, a PostgreSQL database layer using `pg`, and a separate Node.js receipt/locker service.

## Existing PostgreSQL tables mapped in the Django scaffold

- `students`
- `admins`
- `listings`
- `verification_audit_logs`
- `orders`
- `catalog_items`

The Django models use `managed = False` to preserve these existing tables.

## Existing API surface found

- `POST /api/auth/login`
- `POST /api/students/register`
- `GET /api/students/:studentId/verification-status`
- `GET /api/admin/dashboard/stats`
- `GET /api/admin/students`
- `GET /api/admin/students/:studentId/document`
- `POST /api/admin/students/:studentId/decision` (and legacy approve alias)
- `POST /api/listings`
- `GET /api/listings`
- `POST /api/admin/listings/:listingId/decision`
- `GET /api/catalog`
- `GET /api/students/:studentId/profile`
- `PATCH /api/students/:studentId/display-name`
- `POST /api/payment/create-checkout`
- `GET /api/lockers`
- `GET /api/students/:studentId/lockers`
- `GET /api/admin/lockers`
- `POST /api/internal/stock/deduct`
- `GET /api/health/database`

The receipt/locker service remains a separate Node service in the supplied source. It should not be removed as part of the initial Django scaffold.

## Security findings from the inspected code

1. The current API trusts `x-student-id` and `x-admin-id` headers as identity selectors. Those headers can be supplied or changed by a client; they are not authentication credentials. Replace them with server-verified sessions or signed tokens and derive the user ID from the authenticated server-side session.
2. The current checkout endpoint accepts `studentId` in the JSON body and looks up that student. It checks verification status, but the request body does not prove the caller owns that student account. The Django version must derive the buyer from the authenticated session.
3. The frontend stores account state in browser `sessionStorage`. That can be retained only as non-authoritative display state; every protected API operation must independently authenticate and authorize on the server.
4. Student ID images are stored in `Backend/private-uploads`. The migration must preserve private access controls and must never expose the upload directory as public static files.
5. PayMongo secret keys and internal service keys must remain server-side environment variables. Never copy `.env` values into the frontend or commit them.

## Password compatibility

The current Node code uses `bcryptjs` with cost 12. The Django scaffold explicitly verifies existing raw bcrypt hashes and supports Django password hashes for future password writes. Existing hashes are not modified by the login path.

## Current scaffold scope

Django settings, PostgreSQL connection, unmanaged models, CSRF endpoint, database health endpoint, session-based login/logout/current-account endpoints are prepared. The other API routes are not yet migrated. Keep Express running until the replacement endpoints and frontend cookie/CSRF changes are completed and tested.
