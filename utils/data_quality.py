# data_quality.py — Data validation and quality checks (Phase 2)

from datetime import datetime

import pandas as pd

TODAY = pd.Timestamp("2026-03-13")


def _ensure_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with date columns parsed."""
    df = df.copy()
    for col in ["join_date", "chapter_join_date", "renewal_date",
                 "lapse_date", "last_activity_date"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def missing_renewal_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Rows where renewal_date is null or empty.

    Returns: contact_id, pmi_member_id, full_name, email, member_type, status
    """
    df = _ensure_dates(df)
    mask = df["renewal_date"].isna()
    result = df.loc[mask].copy()
    result["full_name"] = result["first_name"] + " " + result["last_name"]
    return result[["contact_id", "pmi_member_id", "full_name",
                    "email", "member_type", "status"]].reset_index(drop=True)


def duplicate_emails(df: pd.DataFrame) -> pd.DataFrame:
    """Rows where email appears more than once.

    Returns: contact_id, email, member_type, status, join_date
    """
    dupes = df[df.duplicated(subset=["email"], keep=False)]
    return (
        dupes[["contact_id", "email", "member_type", "status", "join_date"]]
        .sort_values("email")
        .reset_index(drop=True)
    )


def status_date_mismatches(df: pd.DataFrame) -> pd.DataFrame:
    """Rows where status=Active but renewal_date is in the past.

    Returns: contact_id, pmi_member_id, email, status, renewal_date, days_overdue
    """
    df = _ensure_dates(df)
    mask = (df["status"] == "Active") & (df["renewal_date"] < TODAY)
    result = df.loc[mask].copy()
    result["days_overdue"] = (TODAY - result["renewal_date"]).dt.days
    return result[["contact_id", "pmi_member_id", "email", "status",
                    "renewal_date", "days_overdue"]].reset_index(drop=True)


def get_quality_summary(df: pd.DataFrame) -> dict:
    """Run all quality checks and return a summary dict."""
    missing = missing_renewal_dates(df)
    dupes = duplicate_emails(df)
    mismatches = status_date_mismatches(df)

    return {
        "missing_renewal_count": len(missing),
        "duplicate_email_count": len(dupes),
        "status_mismatch_count": len(mismatches),
        "total_issues": len(missing) + len(dupes) + len(mismatches),
        "last_checked": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
