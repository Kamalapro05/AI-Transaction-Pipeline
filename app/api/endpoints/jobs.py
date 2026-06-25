import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.models import Job, JobStatus, Transaction, JobSummary
from app.worker.tasks import process_job_task

router = APIRouter()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload", status_code=202)
async def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are allowed.")
    
    file_ext = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)
        
    row_count_raw = max(0, contents.count(b'\n') - 1)

    new_job = Job(
        filename=file.filename,
        status=JobStatus.PENDING,
        row_count_raw=row_count_raw
    )
    db.add(new_job)
    db.commit()
    db.refresh(new_job)

    process_job_task.delay(str(new_job.id), file_path)
    
    return {
        "id": str(new_job.id),
        "filename": new_job.filename,
        "status": new_job.status.value if hasattr(new_job.status, 'value') else str(new_job.status),
        "row_count_raw": new_job.row_count_raw,
        "row_count_clean": new_job.row_count_clean,
        "created_at": new_job.created_at.isoformat() if new_job.created_at else None,
        "completed_at": new_job.completed_at.isoformat() if new_job.completed_at else None,
        "error_message": new_job.error_message
    }

@router.get("/{job_id}/status")
def get_job_status(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job_status_str = job.status.value if hasattr(job.status, 'value') else str(job.status)
    
    summary_data = None
    if job_status_str == "completed" and job.summary:
        s = job.summary
        summary_data = {
            "total_spend_inr": float(s.total_spend_inr) if s.total_spend_inr else None,
            "total_spend_usd": float(s.total_spend_usd) if s.total_spend_usd else None,
            "top_merchants": s.top_merchants,
            "anomaly_count": s.anomaly_count,
            "narrative": s.narrative,
            "risk_level": s.risk_level
        }
        
    return {
        "job_id": str(job.id),
        "status": job_status_str,
        "summary": summary_data
    }

@router.get("/{job_id}/results")
def get_job_results(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    transactions = db.query(Transaction).filter(Transaction.job_id == job_id).all()
    summary = db.query(JobSummary).filter(JobSummary.job_id == job_id).first()
    
    job_status_str = job.status.value if hasattr(job.status, 'value') else str(job.status)
    
    # --- NEW: Calculate Per-Category Spend Breakdown ---
    category_spend = {}
    for t in transactions:
        cat = t.category or "Uncategorised"
        amt = float(t.amount) if t.amount else 0.0
        curr = t.currency or "INR"
        key = f"{cat}_{curr}"
        category_spend[key] = category_spend.get(key, 0.0) + amt
    # --------------------------------------------------

    txn_list = []
    for t in transactions:
        txn_list.append({
            "txn_id": t.txn_id,
            "date": t.date.isoformat() if t.date else None,
            "merchant": t.merchant,
            "amount": float(t.amount) if t.amount else None,
            "currency": t.currency,
            "status": t.status,
            "category": t.category,
            "account_id": t.account_id,
            "is_anomaly": t.is_anomaly,
            "anomaly_reason": t.anomaly_reason,
            "llm_category": t.llm_category,
            "llm_raw_response": t.llm_raw_response,
            "llm_failed": t.llm_failed
        })
        
    summary_data = None
    if summary:
        summary_data = {
            "total_spend_inr": float(summary.total_spend_inr) if summary.total_spend_inr else None,
            "total_spend_usd": float(summary.total_spend_usd) if summary.total_spend_usd else None,
            "top_merchants": summary.top_merchants,
            "anomaly_count": summary.anomaly_count,
            "narrative": summary.narrative,
            "risk_level": summary.risk_level
        }
        
    return {
        "job": {
            "id": str(job.id),
            "filename": job.filename,
            "status": job_status_str,
            "row_count_raw": job.row_count_raw,
            "row_count_clean": job.row_count_clean,
            "created_at": job.created_at.isoformat() if job.created_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "error_message": job.error_message
        },
        "transactions": txn_list,
        "category_spend_breakdown": category_spend,
        "summary": summary_data
    }

@router.get("/")
def list_jobs(
    status: Optional[str] = Query(None, description="Filter by status"),
    db: Session = Depends(get_db)
):
    query = db.query(Job)
    if status:
        query = query.filter(Job.status == status)
    
    jobs = query.order_by(Job.created_at.desc()).all()
    
    result = []
    for j in jobs:
        job_status_str = j.status.value if hasattr(j.status, 'value') else str(j.status)
        result.append({
            "id": str(j.id),
            "filename": j.filename,
            "status": job_status_str,
            "row_count_raw": j.row_count_raw,
            "row_count_clean": j.row_count_clean,
            "created_at": j.created_at.isoformat() if j.created_at else None,
            "completed_at": j.completed_at.isoformat() if j.completed_at else None,
            "error_message": j.error_message
        })
        
    return result