import pandas as pd

def detect_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """Flags statistical outliers and currency/merchant mismatches."""
    df['is_anomaly'] = False
    df['anomaly_reason'] = None
    
    # 1. Statistical Outlier: amount > 3x account's median
    medians = df.groupby('account_id')['amount'].transform('median')
    outlier_mask = df['amount'] > (3 * medians)
    df.loc[outlier_mask, 'is_anomaly'] = True
    df.loc[outlier_mask, 'anomaly_reason'] = 'Statistical outlier: amount exceeds 3x account median'
    
    # 2. Currency/Merchant Mismatch: USD but domestic brand (Swiggy, Ola, IRCTC)
    domestic_brands = ['Swiggy', 'Ola', 'IRCTC']
    mismatch_mask = (df['currency'] == 'USD') & (df['merchant'].isin(domestic_brands))
    
    # Append reason if there's already an anomaly reason
    current_reason = df.loc[mismatch_mask, 'anomaly_reason'].fillna('')
    new_reason = current_reason.apply(lambda x: x + ', ' if x else '') + 'Currency mismatch: USD for domestic brand'
    df.loc[mismatch_mask, 'anomaly_reason'] = new_reason
    df.loc[mismatch_mask, 'is_anomaly'] = True
    
    return df