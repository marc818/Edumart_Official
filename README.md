# EduMart — Student Marketplace and Locker System

Second-hand student marketplace for CSU-Carig.

## Run it

```bash
npm install
npm --prefix email install

# Configure your local environment files:
# Backend/.env
# email/.env
# .env (optional, see .env.example)

npm run server
npm run receipt
npm run dev
npm run admin:create
```

## Project structure

- `src/` — Vue frontend
- `Backend/` — Express backend
- `BackendDjango/` — Django backend
- `email/` — Receipt, QR, and email service
- `public/` — Static assets

## Frontend

- Vue 3
- Vite
- Pinia
- Vue Router
- JavaScript

## Backend

- Django REST API
- Express services
- PostgreSQL

## Deployment

- Frontend: Vercel
- Backend: Render
- Database: Neon PostgreSQL
- Hardware kiosk: Raspberry Pi 5

## Security

- Never commit `.env` files or credentials.
- Use environment variables for production secrets.
- Keep `node_modules`, uploaded media, and private files out of Git.
