# Deal IQ

## Local PostgreSQL with pgvector

Semantic search requires PostgreSQL with the pgvector extension. For local development, run the bundled Docker Compose PostgreSQL service and use `DB_PORT=5433` in `.env`.

```powershell
docker compose up -d postgres
.\.venv\Scripts\python.exe manage.py migrate
```

## Meeting Intelligence MVP

Meeting Intelligence is post-meeting only in this MVP. Users upload a recorded meeting video or audio file at `/meeting-intelligence/`; live insights, real-time audio streaming, WebSockets, and live meeting assistants are intentionally out of scope.

Uploaded recordings are saved through Django's `FileField` and default storage. When S3 media storage is enabled with the existing AWS environment variables, recordings are stored under `meeting_recordings/` in the configured bucket.

Required environment:

```text
GROQ_API_KEY=
MEETING_UPLOAD_MAX_MB=200
MEETING_TRANSCRIPTION_MODEL=whisper-large-v3-turbo
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

`ffmpeg` is required when the uploaded file must be converted before transcription, such as `.mov` recordings. Direct audio/transcription-supported uploads such as `.mp3`, `.wav`, `.m4a`, `.mp4`, and `.webm` do not require conversion in the app code.

Run the local flow:

```powershell
docker compose up -d valkey
.\.venv\Scripts\python.exe -m celery -A deal_iq worker -l info
.\.venv\Scripts\python.exe manage.py runserver
```

Then open `/meeting-intelligence/`, upload a small recording, and confirm the meeting moves from uploaded/processing to completed. Verify the transcript, summary, action items, follow-up email draft, AI notes, API usage logs for `meeting_transcription` and `meeting_summary`, and semantic search results for indexed meeting content.

## RAG Chatbot MVP

The RAG Chatbot lets authenticated users ask questions about indexed Deal IQ data at `/rag-chatbot/`. It retrieves relevant `SemanticDocument` rows with the existing Gemini embedding and pgvector semantic search flow, builds a concise context block, sends that context plus the user question to Groq, and saves the chat session, messages, and sources used for each answer.

This MVP stays inside the existing Django stack. It does not add FastAPI, OpenSearch, Airflow, Gradio, Telegram, Ollama, LangGraph, or an agentic RAG workflow.

Required environment:

```text
GROQ_API_KEY=
GEMINI_API_KEY=
RAG_CONTEXT_MAX_CHARS=12000
RAG_DEFAULT_LIMIT=5
RAG_MAX_LIMIT=10
```

Before using the chatbot, make sure semantic documents are indexed:

```powershell
.\.venv\Scripts\python.exe manage.py reindex_semantic_documents --source-type all --limit 50
```

Then run Django and open:

```text
/rag-chatbot/
```

Ask a question such as:

```text
Which clients have retention risk and what should I do next?
```

Confirm the UI shows an answer, source cards, saved chat sessions, and that `APIUsageLog` contains `rag_chatbot_retrieval` and `rag_chatbot_answer` entries.

## AI API Documentation

Swagger UI is available at:

```text
/api/docs/
```

The OpenAPI schema is available at:

```text
/api/schema/
```

The schema intentionally includes only AI-backed endpoints:

```text
POST /api/v1/email-generator/
POST /api/v1/proposal-generator/
POST /api/v1/lead-discovery/find/
POST /api/v1/lead-discovery/refresh/
POST /api/v1/lead-discovery/{company_id}/deal-suggestion/
POST /api/v1/semantic-search/
POST /api/v1/semantic-search/reindex/
POST /api/v1/meeting-intelligence/upload/
POST /api/v1/rag-chatbot/ask/
```

Data-only retrieval endpoints, auth endpoints, health checks, task status endpoints, UI routes, and saved-session/detail routes are intentionally excluded from Swagger.

## Docker Build and Local Load Testing

This project includes a local/dev performance test flow for validating the Django Docker image and measuring safe API behavior under parallel requests. Use this only against local or approved test environments.

The Docker image uses Django's development server with autoreload disabled. The results are useful for local regression checks and resource observation, but they are not production capacity numbers.

### Build the Django image

```powershell
docker build -t deal-iq:perf .
```

### Start local dependencies

The app expects PostgreSQL and Valkey/Redis-compatible services. For local testing:

```powershell
docker compose up -d postgres valkey
```

Valkey is exposed locally on port `6379` and uses this container name:

```text
deal-iq-valkey
```

Confirm it is running:

```powershell
docker compose ps valkey
docker ps --filter "name=deal-iq-valkey"
```

For the app running directly on Windows/PyCharm, use:

```text
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

For an app running inside the same Docker Compose network as the `valkey` service, use:

```text
CELERY_BROKER_URL=redis://valkey:6379/0
CELERY_RESULT_BACKEND=redis://valkey:6379/0
```

Run migrations against the configured database:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
```

### Run the Django container

Use your local `.env` file, but never commit it.

```powershell
docker run --name deal-iq-web --env-file .env -p 8000:8000 deal-iq:perf
```

If the container must connect to PostgreSQL running through Docker Compose from Docker Desktop, set the container database host to `host.docker.internal` or use a Docker network that can reach the compose database. For example:

```powershell
docker run --name deal-iq-web --env-file .env -e DB_HOST=host.docker.internal -e DB_PORT=5433 -e CELERY_BROKER_URL=redis://host.docker.internal:6379/0 -e CELERY_RESULT_BACKEND=redis://host.docker.internal:6379/0 -p 8000:8000 deal-iq:perf
```

Stop and remove the container:

```powershell
docker stop deal-iq-web
docker rm deal-iq-web
```

### Safe endpoint

Use this endpoint for local load testing:

```text
http://localhost:8000/health/
```

`/health/` is available only when `DEBUG=True`. It returns a lightweight Django response for load testing. It does not check Valkey, the database, Groq, Tavily, Gemini, Slack, AWS S3, PDF generation, or semantic reindexing.

Use `/health/deep/` only when you want dependency checks. It checks the database and Valkey with short timeouts and is not the default load-test target.

### Run load tests

Small smoke test:

```powershell
python scripts/performance/load_test.py --url http://localhost:8000/health/ --requests 20 --concurrency 5 --container deal-iq-web --container deal-iq-valkey
```

Larger local test:

```powershell
python scripts/performance/load_test.py --url http://localhost:8000/health/ --requests 500 --concurrency 50 --container deal-iq-web --container deal-iq-valkey
```

The script prints:

```text
total requests, success/failure counts, status code counts, requests/sec,
min/average/p50/p95/p99/max latency, and Docker CPU/memory samples when available
```

Reports are written to:

```text
reports/performance/
```

These report files are local output and are ignored by git.

### Manual CPU and memory watch

```powershell
docker stats deal-iq-web deal-iq-valkey
```

### Do not load test without approval

Do not run high-parallel load tests against endpoints that call paid or quota-limited external services unless explicitly approved:

```text
Groq generation
Tavily lead discovery
Gemini embeddings or semantic reindexing
AWS S3 uploads or PDF generation
Slack notification paths
```

Do not run aggressive tests against production. Do not include secrets, API keys, or raw `.env` values in reports.
