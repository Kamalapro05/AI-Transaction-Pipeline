from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from uuid import UUID
from decimal import Decimal

class JobSummaryResponse(BaseModel):
    total_spend_inr: Optional[Decimal] = None
    total_spend_usd: Optional[Decimal] = None
    # FIXED: Changed from List[Dict] to List[str] because the LLM returns a list of strings
    top_merchants: Optional[List[str]] = None 
    anomaly_count: Optional[int] = None
    narrative: Optional[str] = None
    risk_level: Optional[str] = None
    class Config:
        from_attributes = True

class JobResponse(BaseModel):
    id: UUID
    filename: str
    status: str
    row_count_raw: int
    row_count_clean: Optional[int] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    class Config:
        from_attributes = True

class JobStatusResponse(BaseModel):
    job_id: UUID
    status: str
    summary: Optional[JobSummaryResponse] = None

class TransactionResponse(BaseModel):
    txn_id: Optional[str] = None
    date: datetime
    merchant: str
    amount: Decimal
    currency: str
    status: str
    category: Optional[str] = None
    account_id: str
    is_anomaly: bool
    anomaly_reason: Optional[str] = None
    llm_category: Optional[str] = None
    llm_failed: bool
    class Config:
        from_attributes = True

class JobResultsResponse(BaseModel):
    job: JobResponse
    transactions: List[TransactionResponse]
    summary: Optional[JobSummaryResponse] = None