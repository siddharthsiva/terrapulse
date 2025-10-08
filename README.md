# TerraPulse — Climate Intelligence Dashboard

Starter scaffold for TerraPulse: Flask backend + React frontend, Postgres, Redis, Docker Compose.

Quick start (requires Docker):

1. Copy `.env.example` to `.env` and set values.
2. From project root run:

```powershell
docker-compose up --build
```

This will start:
- backend: Flask API on port 5000
- frontend: React dev server on port 3000
- postgres: 5432
- redis: 6379

Database migrations
-------------------
This project uses Alembic for schema migrations. The backend container uses PostGIS-enabled Postgres.

Locally (if you have DATABASE_URL set and alembic installed in your venv):

```powershell
cd backend
.\.venv\Scripts\Activate
alembic upgrade head
```

Or inside the backend container (docker-compose):

```powershell
docker-compose run --rm backend alembic upgrade head
```

Seeding sample region
---------------------
After running migrations, seed a sample region into PostGIS:

```powershell
docker-compose run --rm backend python manage.py create_tables
docker-compose run --rm backend python manage.py seed_region
```

Running full stack locally
-------------------------
Start everything with docker-compose. If you want to use the real OpenAI API, add `OPENAI_API_KEY` to your `.env` file. For local dev without OpenAI, set `OPENAI_MOCK=1`.

```powershell
copy .env.example .env
# edit .env to set OPENAI_MOCK=1 or set OPENAI_API_KEY
docker-compose up --build
```


Files:
- `backend/` — Flask API
- `frontend/` — React app (Leaflet placeholder)
- `docker-compose.yml` — compose config
- `init_db.sql` — example DB init script
