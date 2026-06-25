import time
import json
import google.generativeai as genai
from app.core.config import settings

genai.configure(api_key=settings.GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.0-flash-lite')

VALID_CATEGORIES = ["Food", "Shopping", "Travel", "Transport", "Utilities", "Cash Withdrawal", "Entertainment", "Other"]

def _call_llm(prompt: str, max_retries: int = 3) -> str:
    for attempt in range(max_retries):
        try:
            response = model.generate_content(prompt)
            text = response.text.strip()
            start = text.find('{')
            end = text.rfind('}')
            if start != -1 and end != -1:
                text = text[start:end+1]
            return text
        except Exception as e:
            print(f"LLM ERROR on attempt {attempt + 1}: {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
            else:
                raise e

def classify_transactions_batch(transactions: list[dict]) -> tuple[dict, str]:
    prompt = f"""
    You are a financial transaction classifier. 
    Given the following transactions, assign each a category from this exact list: {VALID_CATEGORIES}.
    
    Transactions:
    {json.dumps(transactions)}
    
    Return ONLY a valid JSON object mapping txn_id to category. 
    Example: {{"TXN123": "Food", "TXN124": "Shopping"}}
    """
    text = _call_llm(prompt)
    return json.loads(text), text

def generate_narrative_summary(stats: dict) -> dict:
    prompt = f"""
    You are a financial analyst. Based on the following transaction statistics, generate a JSON summary.
    
    Stats:
    {json.dumps(stats)}
    
    Return a JSON object with exactly these keys:
    - total_spend_inr (number)
    - total_spend_usd (number)
    - top_merchants (list of strings, max 3)
    - anomaly_count (number)
    - narrative (string, 2-3 sentences summarizing the spending)
    - risk_level (string, one of: 'low', 'medium', 'high')
    """
    text = _call_llm(prompt)
    return json.loads(text)