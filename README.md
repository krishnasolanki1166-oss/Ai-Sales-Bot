# Ghost Operator AI

Full-stack AI lead outreach agent: monitors Gmail for inbound leads, drafts personalized replies (human-approved), and supports a manual calling workflow.

## Architecture

```
backend/          FastAPI + SQLAlchemy + Gmail API + OpenRouter
frontend/         React + Vite + Tailwind dashboard
```

**Consent model:** Only contacts people who emailed you (Gmail `Leads` label). No auto-dial, no unsolicited outreach.

## Quick start

### 1. Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add OPENROUTER_API_KEY, etc.
uvicorn main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**

### 3. Gmail setup

1. [Google Cloud Console](https://console.cloud.google.com/) → create project → enable **Gmail API**
2. OAuth consent screen → add test user (your email)
3. Credentials → OAuth client (Web) → redirect URI:
   `http://localhost:8000/api/gmail/callback`
4. Download JSON → save as `backend/credentials.json`
5. In Gmail, create label **Leads** and apply it to inbound lead emails
6. Dashboard → **Settings** → Connect Gmail → Sync leads

## API highlights

| Endpoint | Description |
|----------|-------------|
| `POST /api/gmail/sync` | Import leads from Gmail label |
| `GET /api/leads` | List leads |
| `POST /api/leads/{id}/emails/draft` | AI draft (pending review) |
| `POST /api/emails/drafts/{id}/send` | User-approved send |
| `POST /api/leads/{id}/calls/script` | Generate call script |
| `POST /api/leads/{id}/calls` | Log call outcome |
| `GET /api/analytics` | Dashboard metrics |
| `POST /analyze` | Wire lead intelligence (existing) |

## Environment variables

See `backend/.env.example`.
