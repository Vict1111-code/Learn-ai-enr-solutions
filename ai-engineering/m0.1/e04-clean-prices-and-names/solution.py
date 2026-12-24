import pandas as pd

def clean_price(s: pd.Series) -> pd.Series:
    """Strip non-numeric characters (except '.') and parse to float64."""
    # Convert to string dtype so non-string entries (like ints/floats/NaNs) don't break .str
    cleaned = s.astype("string").str.replace(r"[^0-9.]", "", regex=True)
    # Coerce unparseable values (like "" from "n/a" or multiple dots) into NaN
    return pd.to_numeric(cleaned, errors="coerce").astype("float64")

def normalize_name(s: pd.Series) -> pd.Series:
    """Strip leading/trailing whitespace and lowercase while preserving missing values."""
    return s.astype("string").str.strip().str.lower()
