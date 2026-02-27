"""
main.py — FastAPI application
Handles PDF uploads, queues analysis jobs via Celery, and exposes status/results endpoints.
"""

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Depends
from sqlalchemy.orm import Session
import os
import uuid

from database import create_tables, get_db, Analysis
from worker import run_analysis_task

app = FastAPI(title="Financial Document Analyzer")

# Create DB tables on startup
create_tables()


# ── Health Check ──────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    """Health check endpoint."""
    return {"message": "Financial Document Analyzer API is running"}


# ── Submit Analysis Job ───────────────────────────────────────────────────────

@app.post("/analyze", status_code=202)
async def analyze_document(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights"),
    db: Session = Depends(get_db),
):
    """
    Upload a financial PDF and queue it for analysis.
    Returns immediately with a job_id — use GET /status/{job_id} to track progress
    and GET /results/{job_id} to retrieve the completed analysis.
    """
    if not query or not query.strip():
        query = "Analyze this financial document for investment insights"

    # Generate unique job ID and file path
    job_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{job_id}.pdf"

    try:
        os.makedirs("data", exist_ok=True)

        # Save uploaded file — NOTE: file is NOT deleted here;
        # the Celery worker reads and deletes it after processing
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # Create DB record
        job = Analysis(
            id=job_id,
            status="pending",
            query=query.strip(),
            filename=file.filename,
        )
        db.add(job)
        db.commit()

        # Dispatch to Celery worker (non-blocking)
        run_analysis_task.delay(job_id, file_path, query.strip())

        return {
            "job_id": job_id,
            "status": "pending",
            "message": "Analysis queued. Use GET /status/{job_id} to track progress.",
        }

    except Exception as e:
        # Clean up file if job dispatch failed
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
        raise HTTPException(
            status_code=500,
            detail=f"Failed to queue analysis job: {str(e)}"
        )


# ── Check Job Status ──────────────────────────────────────────────────────────

@app.get("/status/{job_id}")
async def get_job_status(job_id: str, db: Session = Depends(get_db)):
    """
    Check the current status of an analysis job.
    Status values: pending | processing | completed | failed
    """
    job = db.query(Analysis).filter(Analysis.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    return {
        "job_id": job.id,
        "status": job.status,
        "filename": job.filename,
        "query": job.query,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
    }


# ── Get Analysis Results ──────────────────────────────────────────────────────

@app.get("/results/{job_id}")
async def get_job_results(job_id: str, db: Session = Depends(get_db)):
    """
    Retrieve the full analysis result for a completed job.
    Returns an error if the job is still pending/processing, or failed.
    """
    job = db.query(Analysis).filter(Analysis.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    if job.status == "pending":
        return {"job_id": job.id, "status": "pending", "message": "Job is queued, not yet started."}

    if job.status == "processing":
        return {"job_id": job.id, "status": "processing", "message": "Analysis is currently running."}

    if job.status == "failed":
        return {
            "job_id": job.id,
            "status": "failed",
            "error": job.error,
            "created_at": job.created_at,
        }

    # Completed
    return {
        "job_id": job.id,
        "status": "completed",
        "query": job.query,
        "analysis": job.result,
        "file_processed": job.filename,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
    }


# ── List All Jobs ─────────────────────────────────────────────────────────────

@app.get("/jobs")
async def list_jobs(db: Session = Depends(get_db)):
    """List all submitted analysis jobs with their statuses."""
    jobs = db.query(Analysis).order_by(Analysis.created_at.desc()).all()
    return [
        {
            "job_id": j.id,
            "status": j.status,
            "filename": j.filename,
            "query": j.query[:80] + "..." if len(j.query) > 80 else j.query,
            "created_at": j.created_at,
        }
        for j in jobs
    ]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)