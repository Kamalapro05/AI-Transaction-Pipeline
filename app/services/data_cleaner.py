import pandas as pd
import uuid

def clean_csv(file_path: str) -> pd.DataFrame:
    """Cleans the messy CSV according to assignment requirements."""
    df = pd.read_csv(file_path)
    
    # 1. Missing txn_id: Fill blanks with generated UUIDs
    df['txn_id'] = df['txn_id'].fillna('').apply(
        lambda x: str(uuid.uuid4()) if not str(x).strip() else str(x).strip()
    )
    
    # 2. Dates: Normalize to ISO 8601 (Handles DD-MM-YYYY and YYYY/MM/DD)
    # dayfirst=True ensures 04-09 is read as Sept 4th, not April 9th
    df['date'] = pd.to_datetime(df['date'], format='mixed', dayfirst=True)
    
    # 3. Amounts: Strip $ and ,, convert to float
    df['amount'] = df['amount'].astype(str).str.replace('$', '').str.replace(',', '').astype(float)
    
    # 4. Casing: Uppercase status and currency
    df['status'] = df['status'].astype(str).str.upper().str.strip()
    df['currency'] = df['currency'].astype(str).str.upper().str.strip()
    
    # 5. Categories: Fill NaN or empty strings with 'Uncategorised'
    df['category'] = df['category'].fillna('Uncategorised').replace('', 'Uncategorised')
    
    # 6. Duplicates: Remove exact duplicate rows (e.g., the duplicate TXN1009 in the CSV)
    df = df.drop_duplicates()
    
    return df