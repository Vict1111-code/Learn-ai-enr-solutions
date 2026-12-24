import pandas as pd


def _key(s: pd.Series) -> pd.Series:
    return s.astype("string").str.strip().str.lower()


def revenue_by_manager(sales: pd.DataFrame, branches: pd.DataFrame) -> pd.DataFrame:
    b = branches.copy()
    b["_k"] = _key(b["branch"])
    if b["_k"].duplicated().any():
        raise ValueError("duplicate branch in branches table")
    s = sales.copy()
    s["_k"] = _key(s["branch"])
    s["revenue"] = s["qty"] * s["price"]
    merged = s.merge(b[["_k", "manager"]], on="_k", how="left")
    merged["manager"] = merged["manager"].fillna("UNASSIGNED")
    out = (
        merged.groupby("manager", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False, kind="stable")
        .reset_index(drop=True)
    )
    return out