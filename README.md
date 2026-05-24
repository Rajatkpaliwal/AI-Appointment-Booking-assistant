# AI Appointment Booking Assistant

A full-stack AI-powered appointment booking chatbot built with **Next.js 15**, **FastAPI**, and **LangGraph**. Users book appointments through a natural-language chat interface. The AI guides them through selecting a service, collecting details, confirming, and saving the booking — creating a Google Calendar event with a Meet link.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 15, React 19, TypeScript, Tailwind CSS |
| Backend | FastAPI, Python 3.12, SQLAlchemy (async) |
| AI | LangGraph state machine, LangChain, Groq (llama-3.3-70b-versatile) |
| Database | SQLite (via aiosqlite) |
| Calendar | Google Calendar API |

---

## Project Structure

```
AI Appointment Booking Assistant/
├── backend/
│   └── src/
│       └── app/
│           ├── main.py               # FastAPI app, lifespan, CORS
│           ├── config/
│           │   ├── settings.py       # Pydantic settings (reads .env)
│           │   ├── database.py       # SQLAlchemy async engine + session
│           │   └── llm_client.py     # ChatGroq client factory
│           ├── models/
│           │   ├── booking.py        # Booking ORM model
│           │   ├── service.py        # Service ORM model
│           │   └── session.py        # ChatSession ORM model
│           ├── routes/
│           │   ├── chat.py           # POST /api/chat
│           │   ├── services_bookings.py  # CRUD for services & bookings
│           │   └── schemas.py        # Pydantic request/response schemas
│           ├── services/
│           │   ├── ai/
│           │   │   ├── booking_graph.py   # Compiled LangGraph graph
│           │   │   ├── graph_state.py     # GraphState TypedDict
│           │   │   ├── nodes.py           # LangGraph node functions
│           │   │   ├── orchestrator.py    # Session management + graph runner
│           │   │   └── prompts.py         # Per-state ChatPromptTemplates
│           │   ├── booking/
│           │   │   └── booking_service.py # Booking creation + conflict check
│           │   ├── services/
│           │   │   └── catalog_service.py # Service seeding + queries
│           │   └── calendar/
│           │       └── google_calendar.py # Google Calendar API wrapper
│           └── middleware/
│               └── logging_middleware.py
├── frontend/
│   └── src/
│       ├── app/                      # Next.js App Router pages
│       ├── components/               # React components
│       ├── hooks/
│       │   └── useChat.ts            # Chat state + sendMessage logic
│       ├── lib/
│       │   └── api.ts                # Backend API client
│       └── types/
│           └── index.ts              # Shared TypeScript types
└── appointments.db                   # SQLite database (auto-created)
```

---

## Database Schema

### Table: `services`

Stores the available appointment service types.

| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | UUID v4 |
| `name` | VARCHAR(100) | NOT NULL, UNIQUE | Service name |
| `description` | TEXT | NOT NULL | Service description |
| `duration_minutes` | INTEGER | NOT NULL | Duration in minutes |
| `is_active` | BOOLEAN | DEFAULT TRUE | Soft delete flag |
| `created_at` | DATETIME | DEFAULT utcnow | Creation timestamp |

---

### Table: `bookings`

Records each appointment booking.

| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | UUID v4 |
| `service_id` | VARCHAR(36) | FK → services.id, NOT NULL | Linked service |
| `customer_name` | VARCHAR(200) | NOT NULL | Customer full name |
| `customer_email` | VARCHAR(200) | NOT NULL | Customer email address |
| `appointment_date` | DATE | NOT NULL | Scheduled date (YYYY-MM-DD) |
| `appointment_time` | TIME | NOT NULL | Scheduled time (HH:MM) |
| `status` | VARCHAR(30) | DEFAULT 'pending' | pending / confirmed / pending_calendar / cancelled |
| `calendar_event_id` | VARCHAR(200) | NULLABLE | Google Calendar event ID |
| `meet_link` | TEXT | NULLABLE | Google Meet URL |
| `created_at` | DATETIME | DEFAULT utcnow | Creation timestamp |
| `updated_at` | DATETIME | DEFAULT utcnow, ON UPDATE | Last update timestamp |

**Relationships:** `bookings.service_id` → `services.id` (many-to-one)

**Conflict check:** Unique constraint on `(service_id, appointment_date, appointment_time)` for active statuses.

---

### Table: `chat_sessions`

Persists the AI conversation state per browser session.

| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | UUID v4 (internal row ID) |
| `session_id` | VARCHAR(36) | UNIQUE, NOT NULL, INDEX | Frontend session UUID (from sessionStorage) |
| `state` | VARCHAR(30) | DEFAULT 'GREET' | Current conversation state |
| `collected_data` | JSON | DEFAULT {} | Collected fields: service, name, email, date, time |
| `messages` | JSON | DEFAULT [] | Conversation history (last 20 turns) |
| `created_at` | DATETIME | DEFAULT utcnow | Session creation timestamp |
| `updated_at` | DATETIME | DEFAULT utcnow, ON UPDATE | Last activity timestamp |

**Conversation states:** `GREET` → `LIST_SERVICES` → `SELECT_SERVICE` → `COLLECT_DETAILS` → `CONFIRM` → `BOOKED`

**Session expiry:** Sessions inactive for more than 24 hours are automatically reset to `GREET`.

---

## Prerequisites

- **Python** 3.12+
- **Node.js** 18+
- **uv** (recommended) or pip for Python package management
- A **Groq API key** — https://console.groq.com

---

## Setup & Installation

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd "AI Appointment Booking Assistant"
```

### 2. Backend — Python environment

```bash
cd backend/src

# Create virtual environment
uv venv

# Activate (Windows)
.venv\Scripts\activate

# Activate (macOS/Linux)
source .venv/bin/activate

# Install dependencies
uv pip install -r requirements.txt
```

> **Note:** If you see a `httpx` / `groq` version conflict error, run:
> ```bash
> pip install "httpx==0.27.2" --force-reinstall
> ```

### 3. Backend — Environment variables

Create a `.env` file inside `backend/src/`:

```env
# Required
GROQ_API_KEY=groq_api_key_here

# App
COMPANY_NAME=Your Company Name
FRONTEND_URL=http://localhost:3000

# Database (SQLite, relative to where uvicorn runs from)
DATABASE_URL=sqlite+aiosqlite:///./appointments.db
SYNC_DATABASE_URL=sqlite:///./appointments.db

# Google Calendar
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REFRESH_TOKEN=
GOOGLE_CALENDAR_ID=primary
```
### 4. Frontend — Node dependencies

```bash
cd frontend   # or the Next.js root folder

npm install
```

### 5. Frontend — Environment variables

Create a `.env.local` file in the Next.js root:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## Running the Project

Open **two terminals** and run both servers simultaneously.

### Terminal 1 — Backend

```bash
cd "AI Appointment Booking Assistant\backend\src"

uvicorn app.main:app --reload --port 8000

# macOS/Linux
uvicorn app.main:app --reload --port 8000
```

You should see:

```
✅ Database ready
🤖 LLM: llama-3.3-70b-versatile  (Groq via LangChain + LangGraph)
🌐 CORS origin: http://localhost:3000
INFO: Application startup complete.
```

Verify the backend is running: [http://localhost:8000/api/health](http://localhost:8000/api/health)

### Terminal 2 — Frontend

```bash
cd "AI Appointment Booking Assistant\frontend"

npm run dev
```

Open the app at: [http://localhost:3000](http://localhost:3000)

---

## Google Calendar Setup (Optional)

To enable automatic Google Calendar event creation with Meet links:

### Step 1 — Google Cloud Console

1. Go to [console.cloud.google.com](https://console.cloud.google.com) and create a project
2. Enable the **Google Calendar API** under APIs & Services → Library
3. Go to **APIs & Services → Credentials → Create Credentials → OAuth 2.0 Client ID**
4. Application type: **Web application**
5. Add `http://localhost:8000/auth/google/callback` as an Authorized Redirect URI
6. Copy the `client_id` and `client_secret`

### Step 2 — OAuth consent screen

Under **APIs & Services → OAuth consent screen**:
- Add your Google account as a **Test user**

### Step 3 — Get the refresh token

Add `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` to your `.env`, then with the backend running visit:

```
http://localhost:8000/auth/google
```

This redirects to Google's consent screen. After approving, the backend prints:

```
✅ Google refresh token obtained. Add to .env: GOOGLE_REFRESH_TOKEN=1//0g...
```

Copy that token into your `.env` as `GOOGLE_REFRESH_TOKEN` and restart the backend.

---

## Testing the AI Booking Flow

### Manual test via the chat UI

1. Open [http://localhost:3000](http://localhost:3000)
2. Type: **"I need to book a demo call"**
3. The bot should respond with available services
4. Select a service and follow the prompts to provide:
   - Your name
   - Your email
   - A future date (format: YYYY-MM-DD, e.g. `2026-08-15`)
   - A time (format: HH:MM, e.g. `14:30`)
5. Confirm the details when prompted
6. A booking confirmation card should appear with your booking ID

### Manual test via API (curl)

```bash
# Test health
curl http://localhost:8000/api/health

# Send a chat message
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id":"test-123","message":"I want to book a consultation"}'

# List services
curl http://localhost:8000/api/services
```

### Expected booking flow

```
User:  "Book a demo call"
Bot:   Lists services (Consultation, Demo Call, Support Session)
User:  "Demo Call"
Bot:   Confirms service, asks for name + email
User:  "John Doe  john@example.com"
Bot:   Asks for date + time
User:  "2026-09-10  14:00"
Bot:   Shows summary, asks to confirm
User:  "Yes"
Bot:   ✅ Booking confirmed — shows booking card with ID
```

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Backend health check |
| POST | `/api/chat` | Send a chat message, get AI reply |
| GET | `/api/services` | List all active services |
| POST | `/api/services` | Create a new service |
| POST | `/api/bookings` | Create a booking directly (bypasses chat) |
| GET | `/api/bookings?email=` | Get all bookings for an email |
| GET | `/api/bookings/{id}` | Get a single booking by ID |
| DELETE | `/api/bookings/{id}` | Cancel a booking |
| GET | `/auth/google` | Start Google OAuth flow |
| GET | `/auth/google/callback` | OAuth callback (handled automatically)|