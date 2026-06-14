# Deal IQ

## Local PostgreSQL with pgvector

Semantic search requires PostgreSQL with the pgvector extension. For local development, run the bundled Docker Compose PostgreSQL service and use `DB_PORT=5433` in `.env`.

```powershell
docker compose up -d postgres
.\.venv\Scripts\python.exe manage.py migrate
```
