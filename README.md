# TenderSense AI

> **Explainable AI platform for automated tender evaluation and eligibility analysis — built for CRPF government procurement.**

No more days-long manual cross-checking. Upload a tender and bidder submissions. Get a criterion-level, explainable, auditable evaluation report in minutes.

---

## What It Does

| Step | What happens |
|---|---|
| Upload tender | LLM extracts all eligibility criteria — financial, technical, compliance, certifications |
| Upload bids | OCR + LLM parses every document — PDFs, scans, Word files, photographs |
| Evaluate | Each bidder gets a criterion-by-criterion verdict with source, value, and reason |
| Review | Ambiguous cases are **never silently rejected** — always flagged for human review |
| Export | Signed audit trail + JSON/CSV report ready for procurement officer sign-off |

---

## Demo

```
Tender:  Min turnover ₹5Cr · 3 similar projects · GST · ISO 9001
Bidders: 5 submissions (mix of typed PDFs, scans, photographs)

Result in ~2 minutes:
  ✅ Eligible (2)       — all criteria passed with evidence
  ❌ Not Eligible (2)   — specific failing criterion identified
  ⚠️  Manual Review (1) — scanned turnover doc, OCR confidence 38%
```

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        React Dashboard                          │
│   Upload → Criteria Review → Evaluation Table → Audit Trail    │
└──────────────────────────┬──────────────────────────────────────┘
                           │ REST API
┌──────────────────────────▼──────────────────────────────────────┐
│                      FastAPI Backend                            │
│                                                                 │
│  ┌─────────────────┐   ┌──────────────────┐   ┌─────────────┐  │
│  │ Document Parser │   │ Criteria Extract │   │  Evaluator  │  │
│  │                 │   │                  │   │             │  │
│  │ PDF (text+scan) │   │ LLM prompt →     │   │ PASS        │  │
│  │ Word / DOCX     │──▶│ structured JSON  │──▶│ FAIL        │  │
│  │ Images / Photos │   │ criteria[]       │   │ MANUAL_REVIEW│  │
│  └────────┬────────┘   └──────────────────┘   └──────┬──────┘  │
│           │                                          │         │
│  ┌────────▼────────┐                       ┌─────────▼──────┐  │
│  │   OCR Engine    │                       │  Audit Service │  │
│  │                 │                       │                │  │
│  │ Tesseract (pri) │                       │ Append-only log│  │
│  │ Cloud (fallback)│                       │ SHA-256 signed │  │
│  └─────────────────┘                       └────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                           │
              ┌────────────▼────────────┐
              │    Anthropic Claude API │
              │  (criteria extraction + │
              │   bid value parsing)    │
              └─────────────────────────┘
```

---

## Folder Structure

```
tendersense-ai/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entry point
│   │   ├── config.py                # Settings via pydantic-settings
│   │   ├── api/routes/
│   │   │   ├── tender.py            # POST /tender/upload
│   │   │   ├── bidder.py            # POST /bidder/upload
│   │   │   ├── evaluation.py        # POST /evaluate
│   │   │   └── report.py            # GET  /report/{id}/json|csv
│   │   ├── core/
│   │   │   ├── ocr_engine.py        # Tesseract + cloud fallback
│   │   │   ├── document_parser.py   # PDF / DOCX / image → text
│   │   │   ├── criteria_extractor.py# LLM: tender → Criterion[]
│   │   │   ├── bid_parser.py        # LLM: bid docs → ExtractedValue[]
│   │   │   ├── evaluator.py         # Verdict engine (pure logic)
│   │   │   └── report_generator.py  # Assemble EvaluationReport
│   │   ├── models/                  # Pydantic models
│   │   └── services/
│   │       ├── llm_service.py       # Anthropic API wrapper
│   │       ├── audit_service.py     # SHA-256 signed audit log
│   │       └── storage_service.py   # File storage
│   ├── tests/
│   │   ├── test_evaluator.py        # 12 unit tests (pure logic)
│   │   └── test_utils.py            # Text + file utility tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/                   # Upload, Criteria, Evaluation, Report
│   │   └── components/              # CriterionCard, VerdictBadge, AuditTrail
│   ├── Dockerfile
│   └── nginx.conf
├── docker-compose.yml
└── README.md  ← you are here
```

---

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- Tesseract OCR (`brew install tesseract` / `apt install tesseract-ocr`)
- An [Anthropic API key](https://console.anthropic.com/)

---

### 1. Clone

```bash
git clone https://github.com/YOUR_USERNAME/tendersense-ai.git
cd tendersense-ai
```

### 2. Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY=sk-ant-...

# Run
uvicorn app.main:app --reload --port 8000
```

API is live at `http://localhost:8000`
Interactive docs at `http://localhost:8000/docs`

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Dashboard at `http://localhost:5173`

### 4. Run Tests

```bash
cd backend
python -m pytest tests/ -v
# 20 tests, 0 failures
```

---

## Docker (Full Stack)

```bash
# From repo root
cp .env.example .env
# Set ANTHROPIC_API_KEY in .env

docker compose up --build
```

| Service | URL |
|---|---|
| Dashboard | http://localhost |
| API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

---

## API Reference

### Upload Tender
```http
POST /tender/upload
Content-Type: multipart/form-data

file: <tender PDF/DOCX/image>
```
Returns `TenderDocument` with extracted `criteria[]`.

### Upload Bidder
```http
POST /bidder/upload
Content-Type: multipart/form-data

bidder_name: "Bharat Construction Pvt. Ltd."
tender_id:   "<tender_id from above>"
files:       <one or more documents>
```

### Run Evaluation
```http
POST /evaluate
Content-Type: application/json

{
  "tender_id": "...",
  "bidder_ids": ["...", "...", "..."]
}
```
Returns full `EvaluationReport` with criterion-level verdicts and audit log.

### Export Report
```http
GET /report/{report_id}/json     # Full report
GET /report/{report_id}/csv      # Summary matrix
```

---

## Verdict Logic

| Condition | Verdict |
|---|---|
| Value meets threshold, confidence ≥ 0.55, OCR ≥ 0.60 | ✅ PASS |
| Value does not meet threshold | ❌ FAIL |
| Mandatory criterion missing entirely | ❌ FAIL |
| Extraction confidence < 0.55 | ⚠️ MANUAL REVIEW |
| OCR confidence < 0.60 | ⚠️ MANUAL REVIEW |
| Numeric parsing not possible | ⚠️ MANUAL REVIEW |
| Optional criterion missing | ✅ PASS (not applicable) |

**A bidder is never silently disqualified.** Every `MANUAL_REVIEW` verdict carries an explicit reason explaining why automated evaluation was not possible.

---

## Audit Trail

Every automated decision is logged with timestamp, actor (`ai` / `system`), and full details. The complete log is SHA-256 hashed for tamper detection and persisted to disk at `reports/audit_{report_id}.json`.

```json
{
  "timestamp": "2025-08-14T09:15:45Z",
  "actor": "ai",
  "action": "[Deccan Builders] Min Turnover: MANUAL_REVIEW — OCR confidence 38%, value unclear",
  "details": {
    "criterion_id": "min_turnover",
    "extracted_value": "unclear",
    "source_document": "ca_certificate_scan.pdf"
  }
}
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| API | FastAPI + Uvicorn |
| LLM | Anthropic Claude Sonnet 4 |
| OCR (primary) | Tesseract 5 |
| OCR (fallback) | Google Document AI |
| PDF parsing | PyMuPDF (fitz) |
| Word parsing | python-docx |
| Data models | Pydantic v2 |
| Frontend | React + Vite + TailwindCSS |
| Containerisation | Docker + Compose |

---

## Deployment

See [Deployment Guide](#deployment-guide) below.

---

## Deployment Guide

### Option A — Railway (Recommended, free tier)

1. Push repo to GitHub
2. Go to [railway.app](https://railway.app) → New Project → Deploy from GitHub
3. Add environment variable: `ANTHROPIC_API_KEY=sk-ant-...`
4. Railway auto-detects Dockerfile and deploys

### Option B — Render

1. New Web Service → connect GitHub repo → select `backend/` as root
2. Build command: `pip install -r requirements.txt`
3. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Add env var: `ANTHROPIC_API_KEY`

### Option C — AWS EC2

```bash
# On your EC2 instance (Ubuntu 22.04)
sudo apt update && sudo apt install -y docker.io docker-compose-plugin git

git clone https://github.com/YOUR_USERNAME/tendersense-ai.git
cd tendersense-ai
cp .env.example .env && nano .env   # set API key

docker compose up -d --build
```

### Option D — Local Production

```bash
# Backend
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4

# Frontend (build static files, serve with any web server)
cd frontend
npm run build
npx serve dist -p 3000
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

---

Built for the national-level hackathon — CRPF Government Procurement theme.
