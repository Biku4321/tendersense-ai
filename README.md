# TenderSense AI

> **Explainable AI platform for automated government tender evaluation — built for CRPF procurement with RAG, fraud detection, conflict analysis, and a full audit trail.**

No more days-long manual cross-checking. Upload a tender and all bidder submissions. Get criterion-level, scored, explainable, tamper-proof evaluation reports in minutes.

---

## Live Demo

```
Tender:  Min turnover ₹5Cr · 3 similar projects · GST · ISO 9001 · EMD ₹10L
Bidders: 5 submissions (typed PDFs, scanned docs, photographs)

Result in ~2 minutes:
  ✅ Eligible (2)       Score: 91/100 (LOW risk) — all criteria passed
  ❌ Not Eligible (2)   Specific failing criterion + source cited
  ⚠️  Manual Review (1)  OCR confidence 38% — never silently rejected

  🔍 Conflict detected:  EMD/Turnover ratio unusually high (18%)
  🚨 Fraud flag:         Bidder A & B share GST number
  💬 Ask tender:         "What is the bid submission deadline?" → AI answers with source
```

---

## What's New in v4.0

| Feature | Description |
|---|---|
| 🧠 RAG Pipeline | Semantic search over tender documents using pgvector + Google embeddings |
| 💬 Tender Q&A | Chat interface — ask any question, get cited answers from the document |
| 📊 Bidder Score | 0–100 score with weighted criteria, not just PASS/FAIL |
| ⚖️ Risk Assessment | LOW / MEDIUM / HIGH risk per bidder with recommendation text |
| 🔍 Conflict Detector | AI finds contradictions in tender criteria (e.g. startup-friendly + 5yr experience) |
| 🚨 Fraud Detection | Shared contacts, emails, GST/PAN numbers, identical documents across bidders |
| 📈 Compare Bidders | Radar chart side-by-side comparison of any selected bidders |
| 📋 Template Library | Save criteria sets, reuse across similar tenders |
| 📊 Excel Export | Color-coded multi-sheet Excel report with embedded charts |
| 🔐 JWT Auth + RBAC | Admin / Evaluator / Viewer roles — all endpoints protected |
| 📡 WebSocket Updates | Real-time evaluation progress via WebSocket |
| 🏢 Multi-tenant | Organization isolation — CRPF, Delhi Police, NDRF each see only their data |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         React Dashboard (v4)                        │
│  Landing → Auth → Dashboard → Upload → Criteria → Q&A Chat         │
│           → Evaluation (Score/Risk/Compare) → Audit Trail           │
│           → Templates                                               │
└────────────────────────────┬────────────────────────────────────────┘
                             │ REST API + WebSocket
┌────────────────────────────▼────────────────────────────────────────┐
│                        FastAPI Backend (v4)                         │
│                                                                     │
│  ┌──────────────┐  ┌───────────────┐  ┌──────────────────────────┐ │
│  │ Doc Parser   │  │ RAG Service   │  │      Evaluator           │ │
│  │              │  │               │  │                          │ │
│  │ PDF text     │  │ Chunk → Embed │  │ PASS / FAIL / REVIEW     │ │
│  │ DOCX         │  │ pgvector HNSW │  │ Score 0-100              │ │
│  │ Images/Scans │  │ Semantic Q&A  │  │ Risk: LOW/MED/HIGH       │ │
│  └──────┬───────┘  └───────────────┘  │ Recommendation text      │ │
│         │                             └────────────┬─────────────┘ │
│  ┌──────▼───────┐  ┌───────────────┐  ┌────────────▼─────────────┐ │
│  │  OCR Engine  │  │Conflict Detect│  │    Fraud Detector        │ │
│  │              │  │               │  │                          │ │
│  │ Tesseract    │  │ Contradictions│  │ Shared contacts/GST/PAN  │ │
│  │ Cloud (fallbk│  │ in criteria   │  │ Identical documents      │ │
│  └──────────────┘  └───────────────┘  │ Similar company names    │ │
│                                       └──────────────────────────┘ │
│  ┌──────────────┐  ┌───────────────┐  ┌──────────────────────────┐ │
│  │ Celery Worker│  │ Template Svc  │  │   Audit Service          │ │
│  │ (async eval) │  │ Save/reuse    │  │   SHA-256 signed log     │ │
│  └──────────────┘  └───────────────┘  └──────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
                             │
           ┌─────────────────┼──────────────────┐
           ▼                 ▼                  ▼
   ┌───────────────┐ ┌──────────────┐ ┌─────────────────┐
   │  PostgreSQL   │ │    Redis     │ │  Google Gemini  │
   │  + pgvector   │ │ (Celery +    │ │  (LLM + Embed)  │
   │  (primary DB) │ │  cache)      │ │                 │
   └───────────────┘ └──────────────┘ └─────────────────┘
```

---

## Folder Structure

```
tendersense-ai/
├── backend/
│   └── app/
│       ├── main.py                    # FastAPI entry point (v4)
│       ├── config.py                  # All settings via pydantic-settings
│       ├── auth/
│       │   ├── routes.py              # /auth/register, /login, /refresh, /me
│       │   ├── security.py            # bcrypt + JWT (access + refresh tokens)
│       │   └── dependencies.py        # get_current_user, require_role()
│       ├── api/routes/
│       │   ├── tender.py              # POST /tender/upload
│       │   ├── bidder.py              # POST /bidder/upload
│       │   ├── evaluation.py          # POST /evaluate/ + /evaluate/async
│       │   ├── report.py              # GET /report/{id}/json|csv
│       │   ├── dashboard.py           # GET /dashboard/stats
│       │   ├── intelligence.py        # RAG Q&A, conflicts, fraud, compare, Excel
│       │   ├── templates.py           # Criteria template CRUD
│       │   ├── tasks.py               # GET /tasks/{id}/status
│       │   ├── websocket_routes.py    # ws:// real-time progress
│       │   └── organization.py        # Multi-tenant org management
│       ├── core/
│       │   ├── document_parser.py     # PDF / DOCX / image → text
│       │   ├── ocr_engine.py          # Tesseract + cloud fallback
│       │   ├── criteria_extractor.py  # LLM: tender → Criterion[] + deadlines
│       │   ├── bid_parser.py          # LLM: bid docs → ExtractedValue[]
│       │   ├── evaluator.py           # Verdict + Score + Risk engine
│       │   ├── conflict_detector.py   # Criteria contradiction analysis
│       │   ├── fraud_detector.py      # Cross-bidder anomaly detection
│       │   ├── report_generator.py    # Assemble EvaluationReport
│       │   └── logging_config.py      # Structured logs + Sentry
│       ├── db/
│       │   ├── database.py            # SQLAlchemy async engine + session
│       │   ├── models.py              # PostgreSQL ORM models
│       │   ├── repositories.py        # DB query layer (Repository pattern)
│       │   └── migrations/            # Alembic migrations
│       ├── models/                    # Pydantic schemas (API contracts)
│       ├── services/
│       │   ├── rag_service.py         # pgvector chunking + embedding + Q&A
│       │   ├── llm_service.py         # Gemini API wrapper
│       │   ├── audit_service.py       # SHA-256 signed append-only log
│       │   ├── storage_service.py     # S3 / local disk abstraction
│       │   ├── s3_service.py          # AWS S3 / Cloudflare R2
│       │   ├── email_service.py       # SendGrid email notifications
│       │   ├── excel_service.py       # openpyxl color-coded export
│       │   └── template_service.py    # Criteria template persistence
│       ├── tasks/
│       │   ├── celery_app.py          # Celery + Redis configuration
│       │   ├── evaluation_tasks.py    # Background evaluation task
│       │   └── email_tasks.py         # Async email sending
│       └── middleware/
│           ├── rate_limiter.py        # slowapi per-IP rate limiting
│           └── security.py            # Security headers middleware
├── frontend/
│   └── src/
│       ├── pages/
│       │   ├── Landing.jsx            # Public landing page
│       │   ├── Login.jsx              # Auth pages (Login + Register)
│       │   ├── Dashboard.jsx          # Analytics with charts
│       │   ├── Upload.jsx             # Tender + bidder upload (drag-drop)
│       │   ├── Criteria.jsx           # Extracted criteria review
│       │   ├── TenderChat.jsx         # RAG Q&A chat interface
│       │   ├── Evaluation.jsx         # Results with score/risk/compare/fraud
│       │   ├── Report.jsx             # Audit trail
│       │   └── Templates.jsx          # Criteria template management
│       ├── api/client.js              # Axios client + auth interceptors
│       ├── store/useTenderStore.js    # Zustand state (auth + workflow)
│       └── App.jsx                    # Router + sidebar layout
├── docker-compose.yml
└── README.md
```

---

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- PostgreSQL 16
- Redis
- Tesseract OCR
- Google Gemini API key

```bash
# macOS
brew install tesseract postgresql redis

# Ubuntu/Debian
sudo apt install tesseract-ocr postgresql redis-server
```

---

### 1. Clone

```bash
git clone https://github.com/YOUR_USERNAME/tendersense-ai.git
cd tendersense-ai
```

### 2. Database Setup

```bash
# Create PostgreSQL database
psql -U postgres -c "CREATE DATABASE tendersense;"

# OR with Docker (easiest)
docker run --name ts-postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=tendersense \
  -p 5432:5432 -d postgres:16

# Redis
docker run --name ts-redis -p 6379:6379 -d redis:7
```

### 3. Backend

```bash
cd backend

python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Edit .env — set GEMINI_API_KEY and DATABASE_URL
```

**.env minimum required:**
```env
GEMINI_API_KEY=your_gemini_api_key
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/tendersense
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your-random-64-char-string
```

```bash
# Run backend (tables auto-created on first start)
uvicorn app.main:app --reload --port 8000
```

API: `http://localhost:8000`
Docs: `http://localhost:8000/docs`

### 4. Celery Worker (optional — for async evaluation)

```bash
# In a separate terminal, from backend/
celery -A app.tasks.celery_app worker --loglevel=info
```

### 5. Frontend

```bash
cd frontend
npm install
npm run dev
```

Dashboard: `http://localhost:5173`

> **Note:** Make sure `frontend/.env` has `VITE_API_BASE_URL=http://localhost:8000` (not `127.0.0.1`)

### 6. Run Tests

```bash
cd backend
pytest tests/ -v
```

---

## Docker (Full Stack)

```bash
cp .env.example .env
# Set GEMINI_API_KEY and SECRET_KEY in .env

docker compose up --build
```

| Service | URL |
|---|---|
| Dashboard | http://localhost:5173 |
| API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

---

## API Reference

### Authentication

```http
POST /auth/register
{ "email": "...", "full_name": "...", "password": "...", "role": "evaluator" }

POST /auth/login
{ "email": "...", "password": "..." }
→ { "access_token": "...", "refresh_token": "...", "role": "evaluator" }
```

All other endpoints require: `Authorization: Bearer <access_token>`

### Core Workflow

```http
POST /tender/upload          multipart — tender PDF/DOCX/image
POST /bidder/upload          multipart — bidder_name, tender_id, files[]
POST /evaluate/              { tender_id, bidder_ids[], run_fraud_detection, run_conflict_detection }
GET  /evaluate/{report_id}   Full EvaluationReport with scores, fraud flags, conflicts
```

### Intelligence Endpoints (v4)

```http
POST /intelligence/tender/{id}/ask           { "question": "What is the bid deadline?" }
POST /intelligence/tender/{id}/index-rag     Index tender for semantic search
GET  /intelligence/tender/{id}/conflicts     Criteria contradiction analysis
GET  /intelligence/report/{id}/fraud         Fraud flags across bidders
POST /intelligence/report/{id}/compare       { "bidder_ids": [...] } → radar chart data
GET  /intelligence/report/{id}/excel         Color-coded Excel download (.xlsx)
```

### Templates

```http
POST /templates/    { "name": "...", "category": "...", "tender_id": "..." }
GET  /templates/    List all saved templates
GET  /templates/{id}
DELETE /templates/{id}
```

### Export

```http
GET /report/{id}/json       Full JSON report
GET /report/{id}/csv        Summary matrix CSV
GET /intelligence/report/{id}/excel   Color-coded Excel (5 sheets)
```

---

## Verdict + Scoring Logic

### Verdict Rules

| Condition | Verdict |
|---|---|
| Value meets threshold, confidence ≥ 0.55, OCR ≥ 0.60 | ✅ PASS |
| Value does not meet threshold | ❌ FAIL |
| Mandatory criterion missing entirely | ❌ FAIL |
| Extraction confidence < 0.55 | ⚠️ MANUAL REVIEW |
| OCR confidence < 0.60 | ⚠️ MANUAL REVIEW |
| Numeric parsing not possible | ⚠️ MANUAL REVIEW |
| Optional criterion missing | ✅ PASS (not applicable) |

**A bidder is never silently disqualified.** Every `MANUAL REVIEW` carries an explicit reason.

### Scoring (v4)

```
Score = Σ (criterion_weight × score_contribution) / Σ weights

score_contribution:
  PASS with value 2× threshold  → 100% of weight
  PASS exactly at threshold      → 70% of weight
  MANUAL REVIEW                  → 50% of weight
  FAIL                           → 0%

Risk Level:
  LOW    → Score ≥ 60, 0–1 review items, no mandatory fails
  MEDIUM → Score 40–60, or 2+ reviews
  HIGH   → Score < 40, or any mandatory fail
```

---

## Fraud Detection

The system automatically cross-checks all bidders for:

- Shared phone numbers or email addresses
- Shared GST / PAN / CIN registration numbers
- Identical document fingerprints (SHA-256 normalized content hash)
- Highly similar documents (>85% text similarity)
- Similar company names (>70% string match)

---

## Conflict Detection

Automatically flags issues in tender criteria:

- Duplicate criteria with conflicting thresholds
- Unusually high EMD-to-turnover ratio
- Startup-favoring language combined with long experience requirements
- Criteria that implicitly waive other mandatory criteria

---

## Security

| Feature | Implementation |
|---|---|
| Passwords | bcrypt hashing — never stored plain |
| JWT tokens | Access (30 min) + Refresh (7 days), HS256 |
| RBAC | Admin / Evaluator / Viewer roles on all endpoints |
| Rate limiting | slowapi — 5/min on evaluation, 20/min on auth |
| Security headers | X-Frame-Options, X-Content-Type-Options, CSP |
| CORS | Explicit origins only — no wildcard |
| Audit trail | SHA-256 signed, append-only, tamper-detectable |

---

## Tech Stack

| Layer | Technology |
|---|---|
| API | FastAPI 0.111 + Uvicorn |
| LLM | Google Gemini 2.5 Flash |
| Embeddings | Google text-embedding-004 |
| Vector DB | PostgreSQL + pgvector (HNSW index) |
| Primary DB | PostgreSQL 16 + SQLAlchemy async + Alembic |
| Task Queue | Celery + Redis |
| OCR (primary) | Tesseract 5 |
| OCR (fallback) | Google Document AI |
| PDF parsing | PyMuPDF (fitz) |
| Word parsing | python-docx |
| Excel export | openpyxl |
| Auth | python-jose + passlib[bcrypt] |
| File storage | Local disk / AWS S3 / Cloudflare R2 |
| Email | SendGrid |
| Error tracking | Sentry SDK |
| Frontend | React 18 + Vite + TailwindCSS |
| State | Zustand |
| Charts | Recharts |
| Containerisation | Docker + Compose |

---

## Environment Variables

```env
# Required
GEMINI_API_KEY=your_gemini_api_key
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/tendersense
SECRET_KEY=your-random-64-char-string-here

# Optional — defaults shown
REDIS_URL=redis://localhost:6379/0
APP_ENV=development
LOG_LEVEL=INFO
MAX_FILE_SIZE_MB=50
FRONTEND_URL=http://localhost:5173
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# S3 / Cloudflare R2 (leave S3_ENABLED=false for local dev)
S3_ENABLED=false
S3_BUCKET_NAME=tendersense-uploads
S3_ACCESS_KEY=
S3_SECRET_KEY=
S3_REGION=auto
S3_ENDPOINT_URL=

# Email (optional)
SENDGRID_API_KEY=
EMAIL_FROM=noreply@tendersense.ai

# Error tracking (optional)
SENTRY_DSN=
```

Generate a secure SECRET_KEY:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## Deployment

### Option A — Render (Recommended)

1. Push repo to GitHub
2. [render.com](https://render.com) → New Web Service → connect repo → select `backend/`
3. Build: `pip install -r requirements.txt`
4. Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add env vars: `GEMINI_API_KEY`, `DATABASE_URL`, `SECRET_KEY`
6. Add PostgreSQL from Render dashboard (free tier available)

### Option B — Railway

1. [railway.app](https://railway.app) → New Project → Deploy from GitHub
2. Add PostgreSQL + Redis plugins
3. Add env vars — Railway auto-sets `DATABASE_URL`

### Option C — Docker (VPS / EC2)

```bash
sudo apt install docker.io docker-compose-plugin
git clone https://github.com/YOUR_USERNAME/tendersense-ai.git
cd tendersense-ai
cp .env.example .env
nano .env    # set GEMINI_API_KEY and SECRET_KEY
docker compose up -d --build
```

---

## GitHub — Push & Commit Commands

### First time (fresh repo)

```bash
# 1. Initialize git (if not already)
git init

# 2. Add remote origin
git remote add origin https://github.com/YOUR_USERNAME/tendersense-ai.git

# 3. Stage all files
git add .

# 4. First commit
git commit -m "feat: initial commit — TenderSense AI v4.0"

# 5. Push to main branch
git push -u origin main
```

### After making changes (day-to-day)

```bash
# See what changed
git status

# Stage specific files
git add backend/app/core/evaluator.py
git add frontend/src/pages/Evaluation.jsx

# Or stage everything
git add .

# Commit with a descriptive message
git commit -m "feat: add bidder scoring and risk assessment"

# Push
git push
```

### Commit message conventions

```bash
git commit -m "feat: add RAG pipeline with pgvector"
git commit -m "fix: CORS issue with 127.0.0.1 origins"
git commit -m "chore: update requirements.txt"
git commit -m "refactor: clean comments from all backend files"
git commit -m "docs: update README with v4 features"
```

### Useful git commands

```bash
git log --oneline          # See commit history
git diff                   # See unstaged changes
git diff --staged          # See staged changes before commit
git restore <file>         # Undo changes to a file
git stash                  # Temporarily save uncommitted work
git stash pop              # Restore stashed work
git pull origin main       # Pull latest from remote
```

---

## Contributing

1. Fork the repo
2. Create a branch: `git checkout -b feature/your-feature`
3. Commit: `git commit -m "feat: describe your change"`
4. Push: `git push origin feature/your-feature`
5. Open a Pull Request

---

## License

MIT License — see [LICENSE](LICENSE) file.