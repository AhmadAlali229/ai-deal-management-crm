# Deal IQ

Deal IQ is a sales intelligence platform for helping sales teams understand clients, track opportunities, and use AI to move faster in daily sales work.

The product idea is simple: give sales representatives and managers one clear workspace for client health, engagement, deal context, email support, meeting preparation, proposal generation, and smart next-step recommendations.

This repository is currently in the backend setup stage. It contains the Django project foundation, PostgreSQL configuration, environment variable setup, and dependency management.

## Vision

Sales teams often work across many tools: CRM records, emails, meeting notes, proposals, spreadsheets, and manager follow-ups. Deal IQ aims to bring the important parts of that workflow into one focused system.

The long-term goal is to help a sales user answer questions like:

- Which clients need attention today?
- Which accounts are at risk?
- Which opportunities are most promising?
- What should I send to this client?
- What happened in the last meeting?
- What is the next best action?

## Planned Product Areas

### Client Intelligence

- Client profiles
- Client health status
- Risk and priority indicators
- Engagement history
- Account notes and activity

### Opportunity Radar

- Company discovery
- Opportunity scoring
- Buying signal analysis
- AI-supported opportunity explanations

### AI Sales Assistant

- Email draft generation
- Client-specific recommendations
- Meeting preparation support
- Proposal content assistance
- Smart next-step suggestions

### Meeting Intelligence

- Meeting context before calls
- AI-generated notes
- Post-meeting summaries
- Follow-up action tracking

### Proposal Workflow

- Proposal preview
- PDF generation
- Client-specific proposal content
- Download and print support

### Admin And Settings

- User management
- Roles and permissions
- Audit logs
- System settings

## Current Status

The project currently includes:

- Django project setup
- Root-level `manage.py`
- PostgreSQL database settings
- `.env` support with `python-dotenv`
- Example environment configuration
- Basic dependency file

The application features are planned and will be implemented step by step.

## Tech Stack

- Python
- Django
- PostgreSQL
- psycopg2-binary
- python-dotenv

## Project Structure

```text
Deal_IQ/
  DealIQ/
    __init__.py
    asgi.py
    settings.py
    urls.py
    wsgi.py
  manage.py
  requirements.txt
  .env.example
  Dockerfile
  ReadMe.MD
```

## Environment Setup

Create a `.env` file in the project root based on `.env.example`.

```env
DEBUG=True
DB_NAME=dealiq_db
DB_USER=postgres
DB_PASSWORD=your-password-here
DB_HOST=localhost
DB_PORT=5432
```

Do not commit the real `.env` file.

## Local Development

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Check the Django project:

```bash
python manage.py check
```

Run the development server:

```bash
python manage.py runserver
```

## Development Notes

- Keep configuration values in `.env`.
- Keep the README updated when the project structure or setup changes.
- Add new Django apps only when a feature area is ready to be implemented.
- Document important product or technical decisions directly in the relevant files or future docs.

## Database Design

The database follows a CRM-style structure. Clients are the main entity, and most business records connect back to a client, including contacts, deals, health analysis, email drafts, engagement alerts, meetings, and proposals.

AUTH_USER
  └── UserProfile
  └── UserPermission
  └── AuditLog

Client
  ├── Contacts
  ├── Deals
  │    ├── Email Drafts
  │    ├── Engagement Alerts
  │    ├── Meetings
  │    └── Proposals
  ├── Client Health
  ├── Email Drafts
  │    └── Email Readiness Checks
  ├── Engagement Alerts
  │    └── Engagement Actions
  ├── Meetings
  │    └── Meeting AI Notes
  └── Proposals

Product
  ├── Deals
  └── Proposals
