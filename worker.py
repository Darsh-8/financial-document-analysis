"""
worker.py — Celery worker for async financial document analysis
Processes jobs from the Redis queue, runs the CrewAI crew, and saves results to SQLite.

Start with:
    celery -A worker worker --loglevel=info
"""

import sys
import os

# Ensure the project directory is in sys.path so local imports (agents, task, database)
# resolve correctly when Celery executes the task function in its worker context
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timezone

from celery import Celery
from langchain_community.document_loaders import PyPDFLoader

from database import SessionLocal, Analysis

# ── Celery app ──────────────────────────────────────────────────────────────
# Redis is both the broker (job queue) and backend (result storage)
celery_app = Celery(
    "financial_analyzer",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _load_pdf_content(file_path: str) -> str:
    """Extract full text from a PDF using PyPDFLoader."""
    loader = PyPDFLoader(file_path=file_path)
    docs = loader.load()
    return "\n".join(doc.page_content.strip() for doc in docs).strip()


def _run_crew(query: str, document_content: str) -> str:
    """Run the CrewAI multi-agent pipeline and return the final result string."""
    # Import here (inside task) to avoid module-level circular imports
    from crewai import Crew, Process
    from agents import financial_analyst, verifier, investment_advisor, risk_assessor
    from task import (
        verification,
        analyze_financial_document as financial_doc_task,
        investment_analysis,
        risk_assessment,
    )

    crew = Crew(
        agents=[verifier, financial_analyst, investment_advisor, risk_assessor],
        tasks=[verification, financial_doc_task, investment_analysis, risk_assessment],
        process=Process.sequential,
    )
    result = crew.kickoff({"query": query, "document_content": document_content})
    return str(result)


# ── Celery Task ───────────────────────────────────────────────────────────────

@celery_app.task(bind=True, name="worker.run_analysis_task")
def run_analysis_task(self, job_id: str, file_path: str, query: str):
    """
    Background task that:
    1. Marks the job as 'processing' in the DB
    2. Loads the PDF text
    3. Runs the CrewAI crew
    4. Saves the result (or error) to the DB
    5. Cleans up the temp file
    """
    db = SessionLocal()
    try:
        # ── Step 1: Mark as processing ──────────────────────────────────────
        job = db.query(Analysis).filter(Analysis.id == job_id).first()
        if not job:
            return  # Job was deleted — nothing to do
        job.status = "processing"
        job.updated_at = datetime.now(timezone.utc)
        db.commit()

        # ── Step 2: Load PDF content ─────────────────────────────────────────
        document_content = _load_pdf_content(file_path)

        # ── Step 3: Run crew ──────────────────────────────────────────────────
        result = _run_crew(query=query, document_content=document_content)

        # ── Step 4: Save result ───────────────────────────────────────────────
        job.status = "completed"
        job.result = result
        job.updated_at = datetime.now(timezone.utc)
        db.commit()

    except Exception as exc:
        # ── Save error ─────────────────────────────────────────────────────
        try:
            job = db.query(Analysis).filter(Analysis.id == job_id).first()
            if job:
                job.status = "failed"
                job.error = str(exc)
                job.updated_at = datetime.now(timezone.utc)
                db.commit()
        except Exception:
            pass
        raise  # Re-raise so Celery marks the task as FAILURE

    finally:
        db.close()
        # ── Step 5: Cleanup temp PDF ──────────────────────────────────────
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
