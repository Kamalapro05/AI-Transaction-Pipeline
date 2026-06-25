import os
import pandas as pd
from datetime import datetime
from app.core.celery_app import celery_app
from app.core.database import SessionLocal
from app.models import Job, JobStatus, Transaction, JobSummary
from app.services.data_cleaner import clean_csv
from app.services.anomaly_detector import detect_anomalies
from app.services.llm_service import classify_transactions_batch, generate_narrative_summary

@celery_app.task(bind=True, name="process_job_task")
def process_job_task(self, job_id: str, file_path: str):
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return {"status": "error", "message": "Job not found"}
        
        job.status = JobStatus.PROCESSING
        db.commit()

        # --- STEP A: Data Cleaning ---
        df = clean_csv(file_path)
        
        # --- STEP B: Anomaly Detection ---
        df = detect_anomalies(df)
        
        # --- STEP C: LLM Classification (Batched as required) ---
        uncategorized = df[df['category'] == 'Uncategorised']
        df['llm_category'] = None
        df['llm_raw_response'] = None # Initialize new column
        df['llm_failed'] = False
        
        if not uncategorized.empty:
            batch_size = 20 
            for i in range(0, len(uncategorized), batch_size):
                batch = uncategorized.iloc[i:i+batch_size]
                batch_dicts = batch[['txn_id', 'merchant', 'notes']].fillna('').to_dict('records')
                
                try:
                    # Unpack the tuple returned by the updated LLM service
                    classifications, raw_text = classify_transactions_batch(batch_dicts)
                    for txn_id, category in classifications.items():
                        df.loc[df['txn_id'] == txn_id, 'category'] = category
                        df.loc[df['txn_id'] == txn_id, 'llm_category'] = category
                        df.loc[df['txn_id'] == txn_id, 'llm_raw_response'] = raw_text
                except Exception as e:
                    df.loc[df['txn_id'].isin(batch['txn_id']), 'llm_failed'] = True
                    print(f"LLM classification failed for batch: {e}")

        # --- STEP D: Narrative Summary (LLM with Robust Python Fallback) ---
        total_spend_inr = float(df[df['currency'] == 'INR']['amount'].sum())
        total_spend_usd = float(df[df['currency'] == 'USD']['amount'].sum())
        top_merchants = df['merchant'].value_counts().head(3).index.tolist()
        anomaly_count = int(df['is_anomaly'].sum())
        
        stats = {
            "total_spend_inr": total_spend_inr,
            "total_spend_usd": total_spend_usd,
            "top_merchants": top_merchants,
            "anomaly_count": anomaly_count
        }
        
        try:
            summary_data = generate_narrative_summary(stats)
        except Exception as e:
            print(f"LLM narrative failed (likely quota limit), using robust Python fallback: {e}")
            merchants_str = ", ".join(top_merchants) if top_merchants else "various merchants"
            if anomaly_count >= 3 or total_spend_inr > 1000000:
                risk_level = "high"
                narrative = (
                    f"The account shows high-risk spending patterns with a total expenditure of "
                    f"₹{total_spend_inr:,.2f} INR and ${total_spend_usd:,.2f} USD. "
                    f"Significant transactions were concentrated at {merchants_str}. "
                    f"Additionally, {anomaly_count} major statistical anomalies were detected, "
                    f"indicating potential fraudulent or unusual activity requiring immediate review."
                )
            elif anomaly_count > 0:
                risk_level = "medium"
                narrative = (
                    f"The user's spending totals ₹{total_spend_inr:,.2f} INR and ${total_spend_usd:,.2f} USD, "
                    f"primarily at {merchants_str}. "
                    f"While regular transactions appear normal, {anomaly_count} anomalies were flagged "
                    f"due to amounts significantly exceeding the account's median, suggesting moderate risk."
                )
            else:
                risk_level = "low"
                narrative = (
                    f"The account demonstrates healthy spending behavior with a total of "
                    f"₹{total_spend_inr:,.2f} INR and ${total_spend_usd:,.2f} USD across {merchants_str}. "
                    f"No anomalies were detected, and all transactions fall within expected statistical ranges."
                )
                
            summary_data = {
                "total_spend_inr": total_spend_inr,
                "total_spend_usd": total_spend_usd,
                "top_merchants": top_merchants,
                "anomaly_count": anomaly_count,
                "narrative": narrative,
                "risk_level": risk_level
            }

        # --- STEP E: Save to Database ---
        db.query(Transaction).filter(Transaction.job_id == job_id).delete()
        db.query(JobSummary).filter(JobSummary.job_id == job_id).delete()
        
        records = df.to_dict('records')
        for r in records:
            txn = Transaction(
                job_id=job_id,
                txn_id=str(r['txn_id']),
                date=r['date'].to_pydatetime() if hasattr(r['date'], 'to_pydatetime') else r['date'],
                merchant=str(r['merchant']),
                amount=float(r['amount']),
                currency=str(r['currency']),
                status=str(r['status']),
                category=str(r['category']),
                account_id=str(r['account_id']),
                is_anomaly=bool(r['is_anomaly']),
                anomaly_reason=str(r['anomaly_reason']) if pd.notnull(r['anomaly_reason']) else None,
                llm_category=str(r['llm_category']) if pd.notnull(r.get('llm_category')) else None,
                llm_raw_response=str(r['llm_raw_response']) if pd.notnull(r.get('llm_raw_response')) else None,
                llm_failed=bool(r.get('llm_failed', False))
            )
            db.add(txn)
            
        summary = JobSummary(
            job_id=job_id,
            total_spend_inr=summary_data['total_spend_inr'],
            total_spend_usd=summary_data['total_spend_usd'],
            top_merchants=summary_data['top_merchants'],
            anomaly_count=summary_data['anomaly_count'],
            narrative=summary_data['narrative'],
            risk_level=summary_data['risk_level']
        )
        db.add(summary)
        
        job.status = JobStatus.COMPLETED
        job.row_count_clean = len(df)
        job.completed_at = datetime.utcnow()
        db.commit()

        if os.path.exists(file_path):
            os.remove(file_path)

        return {"status": "success", "job_id": job_id}

    except Exception as e:
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            job.status = JobStatus.FAILED
            job.error_message = str(e)
            db.commit()
        raise e 
    finally:
        db.close()