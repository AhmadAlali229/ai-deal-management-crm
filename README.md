# Deal IQ

Deal IQ is an AI-powered deal management CRM for sales teams. It combines the core parts of a CRM, such as clients, contacts, deals, activities, meetings, proposals, and account health, with AI workflows that help a sales user research leads, write client-facing material, summarize meetings, search company knowledge, and ask questions across indexed CRM data.

The project is built as a practical full-stack Django application. It includes browser pages for users, REST APIs for AI-backed workflows, background processing with Celery, PostgreSQL with pgvector for semantic search, and integrations with Groq, Gemini, Tavily, AWS S3, Google OAuth, and Slack-style notification hooks.

## Project Idea

Sales teams often keep important deal context in scattered places: meeting recordings, notes, emails, CRM records, proposal drafts, activity history, and lead research. Deal IQ is designed around one idea: keep the CRM as the source of truth, then use AI to make that data easier to act on.

The app focuses on post-meeting and deal-support workflows:

- Capture client, contact, product, deal, activity, and meeting information.
- Generate emails and proposals from structured CRM context.
- Discover and enrich leads using search plus LLM summarization.
- Convert meeting recordings into transcripts, summaries, action items, and follow-up drafts.
- Index CRM and meeting content into semantic documents.
- Ask natural-language questions through a RAG chatbot grounded in indexed Deal IQ data.
- Track API usage so AI features are visible from an operations and cost-monitoring perspective.

## Main Features

### CRM Core

- Client and contact management.
- Product and deal tracking.
- Client health records.
- Activity tracking with activity types, linked records, and guests.
- Meeting records and AI-generated meeting notes.
- User profiles, permissions, audit logs, and authentication flows.

### AI Email Generator

- Generates client-ready email drafts from sales context.
- Supports readiness checks before sending.
- Stores generated drafts so work can be reviewed later.

### AI Proposal Generator

- Generates proposal content from deal and client information.
- Produces proposal records.
- Supports PDF generation with ReportLab.
- Can store generated proposal media in S3 when AWS media storage is configured.

### Lead Discovery

- Uses Tavily search to discover company and lead information.
- Uses Groq-backed LLM processing to turn raw search results into structured sales intelligence.
- Tracks lead companies, people, sources, and contact status.
- Includes throttling and API usage logging for safer AI/search usage.

### Semantic Search

- Uses Gemini embeddings and PostgreSQL pgvector.
- Indexes CRM and meeting content into `SemanticDocument` records.
- Supports semantic retrieval through API endpoints and management commands.
- Provides the retrieval layer used by the RAG chatbot.

### Meeting Intelligence

- Lets users upload recorded meeting audio or video.
- Transcribes recordings with Groq Whisper models.
- Generates meeting summaries, action items, follow-up email drafts, and AI notes.
- Stores uploaded recordings through Django storage, with optional S3-backed media storage.
- This MVP is post-meeting only; live meeting assistants, real-time streaming, WebSockets, and live insights are intentionally out of scope.

### RAG Chatbot

- Lets authenticated users ask questions about indexed Deal IQ data.
- Retrieves relevant semantic documents with pgvector.
- Sends grounded context plus the question to Groq.
- Saves chat sessions, messages, and sources used for answers.
- Keeps the implementation inside the Django stack instead of adding a separate RAG framework.

### API Documentation

- Uses drf-spectacular to expose OpenAPI schema and Swagger UI.
- Documents the AI-backed API surface while keeping internal UI and data-only routes out of the public API docs.

### Operations and Best Practices

- Docker support for local app builds.
- Docker Compose services for PostgreSQL with pgvector and Valkey.
- Celery background worker support.
- Health endpoints for safe local load testing.
- Performance test script with CPU and memory sampling.
- Environment-based configuration through `.env`.
- Branch-based development history with feature branches and merge commits.

## Tech Stack

### Backend

- Python 3.12
- Django 5.2
- Django REST Framework
- Simple JWT authentication
- social-auth-app-django for Google OAuth
- drf-spectacular for OpenAPI and Swagger docs

### AI and Search

- Groq for LLM generation and meeting transcription
- Gemini embeddings through `google-genai`
- Tavily for lead discovery search
- PostgreSQL pgvector for semantic search

### Data and Background Jobs

- PostgreSQL 16 with pgvector
- Valkey/Redis-compatible broker
- Celery for asynchronous work
- Django ORM migrations

### Files and Documents

- Django file storage
- django-storages and boto3 for optional AWS S3 media storage
- ReportLab for PDF proposal generation

### DevOps and Testing Support

- Docker
- Docker Compose
- Local health endpoints
- Custom performance/load test script

## Application Routes

### UI Pages

```text
/login/
/signup/
/home/
/clients/
/activities/
/profile/
/email-generator/
/proposal-generator/
/lead-discovery/
/semantic-search/
/meeting-intelligence/
/rag-chatbot/
/business-card/
```

### API Routes

```text
/api/auth/login/
/api/auth/refresh/
/api/schema/
/api/docs/
/api/v1/email-generator/
/api/v1/proposal-generator/
/api/v1/lead-discovery/
/api/v1/semantic-search/
/api/v1/meeting-intelligence/
/api/v1/rag-chatbot/
/api/v1/clients/
/api/v1/activities/
/api/v1/activity-types/
/api/v1/business-card/
```

Swagger UI is available at:

```text
/api/docs/
```

The OpenAPI schema is available at:

```text
/api/schema/
```

## Data Model Overview

The application includes models for:

- Users, profiles, and permissions.
- Clients, contacts, products, deals, and client health.
- Email drafts and email readiness checks.
- Engagement alerts and engagement actions.
- Meetings and AI meeting notes.
- Proposals and generated proposal files.
- Audit logs and AI API usage logs.
- Semantic documents for vector search.
- RAG chat sessions, messages, and sources.
- Lead companies, lead people, lead sources, and contact status.
- Activity types, activities, linked records, and guests.

## Local Setup

### 1. Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env` and fill in the values needed for the features you want to test.

Core local values:

```text
DEBUG=True
DB_NAME=dealiq_db
DB_USER=postgres
DB_PASSWORD=your-password-here
DB_HOST=localhost
DB_PORT=5433
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

AI and integration values:

```text
GROQ_API_KEY=
TAVILY_API_KEY=
GEMINI_API_KEY=
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
NOTIFICATION_SLACK_WEB_HOOK=
```

Optional AWS S3 media storage:

```text
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_STORAGE_BUCKET_NAME=
AWS_S3_REGION_NAME=us-east-2
AWS_S3_FILE_OVERWRITE=False
AWS_DEFAULT_ACL=None
```

### 4. Start local services

Semantic search requires PostgreSQL with the pgvector extension. The bundled Docker Compose file starts PostgreSQL on local port `5433` and Valkey on local port `6379`.

```powershell
docker compose up -d postgres valkey
```

### 5. Run migrations

```powershell
.\.venv\Scripts\python.exe manage.py migrate
```

### 6. Start Django

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Open:

```text
http://localhost:8000/
```

### 7. Start Celery for background tasks

In a second terminal:

```powershell
.\.venv\Scripts\python.exe -m celery -A deal_iq worker -l info
```

## Feature Setup Notes

### Semantic Search

Semantic search uses Gemini embeddings and pgvector. Configure:

```text
GEMINI_API_KEY=
EMBEDDING_PROVIDER=gemini
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSIONS=768
SEMANTIC_SEARCH_DEFAULT_LIMIT=5
SEMANTIC_SEARCH_MAX_LIMIT=20
```

Index semantic documents:

```powershell
.\.venv\Scripts\python.exe manage.py reindex_semantic_documents --source-type all --limit 50
```

### Meeting Intelligence

Required environment:

```text
GROQ_API_KEY=
MEETING_UPLOAD_MAX_MB=200
MEETING_TRANSCRIPTION_MODEL=whisper-large-v3-turbo
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

`ffmpeg` is required when the uploaded file must be converted before transcription, such as `.mov` recordings. Direct audio/transcription-supported uploads such as `.mp3`, `.wav`, `.m4a`, `.mp4`, and `.webm` do not require conversion in the app code.

Run the flow:

```powershell
docker compose up -d valkey
.\.venv\Scripts\python.exe -m celery -A deal_iq worker -l info
.\.venv\Scripts\python.exe manage.py runserver
```

Then open `/meeting-intelligence/`, upload a small recording, and confirm the meeting moves from uploaded/processing to completed.

### RAG Chatbot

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

Then open:

```text
/rag-chatbot/
```

Example question:

```text
Which clients have retention risk and what should I do next?
```

## Docker Usage

Build the Django image:

```powershell
docker build -t deal-iq:perf .
```

Start dependencies:

```powershell
docker compose up -d postgres valkey
```

Run the Django container:

```powershell
docker run --name deal-iq-web --env-file .env -p 8000:8000 deal-iq:perf
```

If the container needs to reach PostgreSQL and Valkey running through Docker Desktop from the host, use `host.docker.internal`:

```powershell
docker run --name deal-iq-web --env-file .env -e DB_HOST=host.docker.internal -e DB_PORT=5433 -e CELERY_BROKER_URL=redis://host.docker.internal:6379/0 -e CELERY_RESULT_BACKEND=redis://host.docker.internal:6379/0 -p 8000:8000 deal-iq:perf
```

Stop and remove the container:

```powershell
docker stop deal-iq-web
docker rm deal-iq-web
```

## Health Checks and Load Testing

Use this endpoint for local load testing:

```text
http://localhost:8000/health/
```

`/health/` is available only when `DEBUG=True`. It returns a lightweight Django response for load testing. It does not check Valkey, the database, Groq, Tavily, Gemini, Slack, AWS S3, PDF generation, or semantic reindexing.

Use `/health/deep/` only when dependency checks are needed. It checks the database and Valkey with short timeouts.

Small smoke test:

```powershell
python scripts/performance/load_test.py --url http://localhost:8000/health/ --requests 20 --concurrency 5 --container deal-iq-web --container deal-iq-valkey
```

Larger local test:

```powershell
python scripts/performance/load_test.py --url http://localhost:8000/health/ --requests 500 --concurrency 50 --container deal-iq-web --container deal-iq-valkey
```

The script prints request totals, success and failure counts, status code counts, requests per second, latency percentiles, and Docker CPU/memory samples when available.

Reports are written to:

```text
reports/performance/
```

These report files are local output and are ignored by git.

Do not run aggressive tests against production. Do not run high-parallel tests against paid or quota-limited external services without approval.

## Branching Workflow

The repository is organized with a main development branch plus feature branches. The current workflow uses:

- `dev` for integrated development work.
- `staging` for pre-release validation.
- `master` for the main stable branch.
- `feature/...` branches for isolated feature work.
- Named topic branches for larger platform changes such as authentication, Redis/Celery, Docker, Swagger, semantic search, meeting intelligence, and usage monitoring.

This keeps the history reviewable: each major feature can be developed on its own branch, merged into `dev`, validated, and then promoted forward.

## Notes

- Do not commit `.env`, API keys, uploaded media, generated reports, or local logs.
- Use `/api/docs/` to inspect the documented AI API endpoints.
- Use the management command before testing semantic search or the RAG chatbot.
- Use Celery and Valkey when testing meeting intelligence or any asynchronous workflow.
