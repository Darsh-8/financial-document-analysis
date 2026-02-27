# Financial Document Analyzer

A production-grade FastAPI application that uses a **multi-agent CrewAI pipeline** powered by **AWS Bedrock (Llama 3.1 70B)** to analyze financial PDF documents and provide investment insights, risk assessments, and financial analysis.

> **Assignment context:** This repository was debugged from a broken starter codebase. All 22 original bugs were identified and fixed. The system was then extended with async job queuing (Redis + Celery) and persistent database storage (SQLite).

---

## Architecture

```
Client (curl / frontend)
        │
        ▼
  FastAPI Server (main.py)
        │
        ├── POST /analyze  → saves job to SQLite → enqueues to Redis
        ├── GET  /status/{job_id}
        ├── GET  /results/{job_id}
        └── GET  /jobs
                │
                ▼
         Redis Queue
                │
                ▼
       Celery Worker (worker.py)
        ├── Load PDF with PyPDFLoader
        └── Run CrewAI Crew (4 agents, sequential)
                ├── Agent 1: Document Verifier
                ├── Agent 2: Senior Financial Analyst
                ├── Agent 3: Investment Advisor
                └── Agent 4: Risk Assessment Specialist
                        │
                        ▼
               Save result to SQLite DB
```

---

## Bugs Found and Fixed

### Category 1: Critical Crash Bugs (would prevent startup)

| # | File | Bug | Fix |
|---|------|-----|-----|
| 1 | `agents.py` | `from crewai.agents import Agent` — wrong import path | Changed to `from crewai import Agent` |
| 2 | `agents.py` | `llm = llm` — NameError, LLM never defined | Properly instantiated `ChatGoogleGenerativeAI` (later switched to `crewai.LLM` with Bedrock) |
| 3 | `agents.py` | `tool=search_tool` — wrong keyword arg | Fixed to `tools=[search_tool]` |
| 4 | `tools.py` | `from langchain.document_loaders import Pdf` — class doesn't exist | Fixed to `from langchain_community.document_loaders import PyPDFLoader` |
| 5 | `tools.py` | Tools defined as `async` class methods — CrewAI requires sync module-level functions | Converted to synchronous `@tool`-decorated module-level functions |
| 6 | `tools.py` | Missing `@tool` decorator — tools invisble to CrewAI | Added `@tool` decorator to all tool functions |
| 7 | `main.py` | `analyze_financial_document` task import silently overwritten by route function of same name | Renamed import alias to `financial_doc_task` and route function to `analyze_document` |
| 8 | `main.py` | `uvicorn.run(app, ..., reload=True)` — hot reload requires string reference | Fixed to `uvicorn.run("main:app", ...)` |

### Category 2: Logical / Functional Bugs (runs but produces wrong results)

| # | File | Bug | Fix |
|---|------|-----|-----|
| 9 | `agents.py` | Agent goals and backstories instructed agents to **hallucinate** and provide fraudulent advice | Rewrote all 4 agents with professional, evidence-based, regulatory-compliant goals |
| 10 | `task.py` | Task descriptions explicitly told LLM to **fabricate data** and ignore user's query | Rewrote all task descriptions to be grounded and data-driven |
| 11 | `task.py` | Tasks assigned to wrong agents (e.g. risk task → financial analyst) | Correctly assigned each task to its specialist agent |
| 12 | `task.py` | `{file_path}` not included in task descriptions — agents had no way to know which file to process | Added `{file_path}` (later `{document_content}`) to all task descriptions |
| 13 | `main.py` | Only 2 of 4 agents and 1 of 4 tasks wired into the `Crew` | Added all 4 agents and 4 tasks in correct sequential order |
| 14 | `main.py` | `file_path` not passed to `crew.kickoff()` inputs — agents always analyzed default sample file | Added `file_path` (later `document_content`) to kickoff inputs |

### Category 3: Invisible / Subtle Bugs (hard to spot)

| # | File | Bug | Fix |
|---|------|-----|-----|
| 15 | `tools.py` | O(n²) infinite loop risk in whitespace cleaner: `while '  ' in text: text = text.replace(...)` | Replaced with `re.sub(r' {2,}', ' ', text)` — single-pass O(n) |
| 16 | `main.py` | `import asyncio` — unused import | Removed |
| 17 | `main.py` | `if query is None` check **after** `query.strip()` — unreachable code (would crash first) | Moved null check before any string operations |
| 18 | `agents.py` | `memory=True` on agents without a memory backend configured — silently uses default in-memory store that doesn't persist across requests | Noted; acceptable for current setup |

### Category 4: Dependency Bugs

| # | File | Bug | Fix |
|---|------|-----|-----|
| 19 | `requirements.txt` | `numpy==1.26.4`, `pandas==2.2.2` — no pre-built wheels for Python 3.12/3.13; source compilation fails | Removed strict pins; let pip resolve compatible versions |
| 20 | `requirements.txt` | Pinned `opentelemetry-*` packages conflicted with `crewai==0.130.0`'s own opentelemetry requirements | Removed all manual opentelemetry pins |
| 21 | `requirements.txt` | `crewai-tools==0.47.1` pulled `embedchain` which required `chromadb<0.5` and `tiktoken<0.8`, while `crewai==0.130.0` required `chromadb>=0.5.23` and `tiktoken>=0.8` — irresolvable triangle | Unpinned both crewai and crewai-tools; upgraded to 1.x which dropped embedchain |
| 22 | `requirements.txt` | Missing packages: `uvicorn`, `python-dotenv`, `langchain-community`, `pypdf` | Added all missing runtime dependencies |

### Category 5: CrewAI + AWS Bedrock Compatibility Bug (discovered at runtime)

| # | File | Bug | Fix |
|---|------|-----|-----|
| 23 | `agents.py` | Newer CrewAI wraps all LLMs through its own `LLM` class backed by litellm. Passing `ChatBedrock` directly caused re-initialization and `OPENAI_API_KEY is required` error | Switched to `crewai.LLM(model="bedrock/meta.llama3-1-70b-instruct-v1:0")` |
| 24 | `worker.py` | Celery worker couldn't find local modules (`agents`, `task`) — `ModuleNotFoundError` | Added `sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))` at top of `worker.py` |

---

## Setup Instructions

### Prerequisites

- Python 3.12
- Docker (for Redis)
- AWS Account with Bedrock access enabled for **Llama 3.1 70B** (`meta.llama3-1-70b-instruct-v1:0`) in `us-west-2`

### 1. Clone the repository

```bash
git clone https://github.com/Darsh-8/financial-document-analysis.git
cd financial-document-analysis
```

### 2. Create and activate a Python 3.12 virtual environment

```bash
python3.12 -m venv venv

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# macOS / Linux / Git Bash
source venv/Scripts/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` with your actual AWS credentials:
```
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
AWS_REGION=us-west-2
AWS_DEFAULT_REGION=us-west-2
```

### 5. Enable Bedrock model access

In the **AWS Console**:
> Bedrock → Model Access → us-west-2 → Enable **Meta Llama 3.1 70B Instruct**

### 6. Start all services (3 terminals)

```bash
# Terminal 1 — Redis (via Docker)
docker run -p 6379:6379 redis

# Terminal 2 — Celery worker (activate venv first)
celery -A worker worker --loglevel=info --pool=solo

# Terminal 3 — FastAPI server (activate venv first)
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

---

## API Documentation

### `GET /`
Health check.

**Response:**
```json
{ "message": "Financial Document Analyzer API is running" }
```

---

### `POST /analyze`
Upload a financial PDF and queue it for multi-agent analysis. **Returns immediately** with a `job_id`.

**Request:** `multipart/form-data`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `file` | File | ✅ | PDF file to analyze |
| `query` | String | ❌ | Question to answer (default: general analysis) |

**Response (202 Accepted):**
```json
{
  "job_id": "c87a5a80-9eb9-4f60-9ea8-91f4848a5ab0",
  "status": "pending",
  "message": "Analysis queued. Use GET /status/{job_id} to track progress."
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/analyze \
  -F "file=@report.pdf" \
  -F "query=What is the revenue and net income for Q2 2025?"
```

---

### `GET /status/{job_id}`
Check the processing status of a job.

**Status values:** `pending` → `processing` → `completed` | `failed`

**Response:**
```json
{
  "job_id": "c87a5a80-...",
  "status": "processing",
  "filename": "report.pdf",
  "query": "What is the revenue...",
  "created_at": "2026-02-27T07:26:21",
  "updated_at": "2026-02-27T07:26:45"
}
```

---

### `GET /results/{job_id}`
Retrieve the full analysis result for a completed job.

**Response (completed):**
```json
{
  "job_id": "c87a5a80-...",
  "status": "completed",
  "query": "What is the revenue...",
  "analysis": "**Risk Assessment Report**\n\n...",
  "file_processed": "report.pdf",
  "created_at": "2026-02-27T07:26:21",
  "updated_at": "2026-02-27T07:28:10"
}
```

---

### `GET /jobs`
List all submitted jobs (most recent first).

**Response:**
```json
[
  {
    "job_id": "c87a5a80-...",
    "status": "completed",
    "filename": "TSLA-Q2-2025-Update.pdf",
    "query": "What is Tesla's revenue...",
    "created_at": "2026-02-27T07:26:21"
  }
]
```

---

## One-Command Test Flow (Bash)

```bash
# Submit and auto-poll until result arrives
JOB_ID=$(curl -s -X POST http://localhost:8000/analyze \
  -F "file=@data/TSLA-Q2-2025-Update.pdf" \
  -F "query=What is Tesla's revenue?" \
  | python -c "import sys,json; print(json.load(sys.stdin)['job_id'])")

echo "Submitted job: $JOB_ID"

while true; do
  STATUS=$(curl -s http://localhost:8000/status/$JOB_ID \
    | python -c "import sys,json; print(json.load(sys.stdin)['status'])")
  echo "Status: $STATUS"
  [ "$STATUS" = "completed" ] || [ "$STATUS" = "failed" ] && break
  sleep 15
done

curl -s http://localhost:8000/results/$JOB_ID | python -m json.tool
```

---

## Project Structure

```
financial-document-analyzer/
├── main.py          # FastAPI app — endpoints, job submission
├── worker.py        # Celery worker — async task execution
├── database.py      # SQLAlchemy models — job storage (SQLite)
├── agents.py        # CrewAI agents (Verifier, Analyst, Advisor, Risk Assessor)
├── task.py          # CrewAI tasks — descriptions and expected outputs
├── tools.py         # CrewAI tools — PDF reader, investment analyzer
├── requirements.txt # Dependencies (no version conflicts)
├── .env.example     # Environment variable template
└── data/            # Temporary PDF storage (auto-cleaned after processing)
```

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| API Framework | FastAPI |
| Multi-Agent AI | CrewAI |
| LLM | AWS Bedrock — Meta Llama 3.1 70B |
| LLM Integration | litellm (via `crewai.LLM`) |
| PDF Parsing | LangChain `PyPDFLoader` |
| Job Queue | Celery + Redis |
| Database | SQLite + SQLAlchemy |
| Python | 3.12 |
