# metrics.py — Membership KPI calculations (Phase 2)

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


def _last_12_months() -> list[str]:
    """Return list of YYYY-MM strings for the last 12 months before TODAY."""
    months = []
    for i in range(12, 0, -1):
        dt = TODAY - pd.DateOffset(months=i)
        months.append(dt.strftime("%Y-%m"))
    return months


def retention_rate(df: pd.DataFrame) -> pd.DataFrame:
    """Per-month retention rate for the last 12 months.

    Returns: month, active_count, start_count, retention_rate_pct
    """
    df = _ensure_dates(df)
    months = _last_12_months()
    rows = []

    for m in months:
        month_start = pd.Timestamp(m + "-01")
        month_end = month_start + pd.offsets.MonthEnd(0)

        # Members who were active at start of month:
        # joined before month_start AND (not lapsed OR lapsed after month_start)
        start_mask = (
            (df["join_date"] <= month_start)
            & (
                (df["lapse_date"].isna())
                | (df["lapse_date"] >= month_start)
            )
        )
        start_count = int(start_mask.sum())

        # Members still active at end of month
        end_mask = (
            start_mask
            & (
                (df["lapse_date"].isna())
                | (df["lapse_date"] > month_end)
            )
        )
        active_count = int(end_mask.sum())

        rate = round(active_count / start_count * 100, 1) if start_count > 0 else 0.0
        rows.append({
            "month": m,
            "active_count": active_count,
            "start_count": start_count,
            "retention_rate_pct": rate,
        })

    return pd.DataFrame(rows)


def lapse_rate(df: pd.DataFrame) -> pd.DataFrame:
    """Per-month lapse rate for the last 12 months.

    Returns: month, lapsed_count, total_count, lapse_rate_pct
    """
    df = _ensure_dates(df)
    months = _last_12_months()
    rows = []

    for m in months:
        month_start = pd.Timestamp(m + "-01")
        month_end = month_start + pd.offsets.MonthEnd(0)

        # Total members at start of month (joined before month_start, not yet lapsed)
        total_mask = (
            (df["join_date"] <= month_start)
            & (
                (df["lapse_date"].isna())
                | (df["lapse_date"] >= month_start)
            )
        )
        total_count = int(total_mask.sum())

        # Lapsed during this month
        lapsed_mask = (
            (df["lapse_date"] >= month_start)
            & (df["lapse_date"] <= month_end)
        )
        lapsed_count = int(lapsed_mask.sum())

        rate = round(lapsed_count / total_count * 100, 1) if total_count > 0 else 0.0
        rows.append({
            "month": m,
            "lapsed_count": lapsed_count,
            "total_count": total_count,
            "lapse_rate_pct": rate,
        })

    return pd.DataFrame(rows)


def mom_growth(df: pd.DataFrame) -> pd.DataFrame:
    """Month-over-month net member change for last 12 months.

    Returns: month, member_count, previous_count, net_change, growth_pct
    """
    df = _ensure_dates(df)
    # Include one extra month so we have a "previous" for the first month
    all_months = []
    for i in range(13, 0, -1):
        dt = TODAY - pd.DateOffset(months=i)
        all_months.append(dt.strftime("%Y-%m"))

    counts = []
    for m in all_months:
        month_end = pd.Timestamp(m + "-01") + pd.offsets.MonthEnd(0)
        active_mask = (
            (df["join_date"] <= month_end)
            & (
                (df["lapse_date"].isna())
                | (df["lapse_date"] > month_end)
            )
        )
        counts.append(int(active_mask.sum()))

    rows = []
    for i in range(1, len(all_months)):
        prev = counts[i - 1]
        curr = counts[i]
        net = curr - prev
        growth = round(net / prev * 100, 1) if prev > 0 else 0.0
        rows.append({
            "month": all_months[i],
            "member_count": curr,
            "previous_count": prev,
            "net_change": net,
            "growth_pct": growth,
        })

    return pd.DataFrame(rows)


def cohort_table(df: pd.DataFrame) -> pd.DataFrame:
    """Members grouped by join quarter showing long-term retention.

    Returns: join_cohort, total_members, still_active, retention_pct
    """
    df = _ensure_dates(df)
    df = df.copy()
    df["join_cohort"] = df["join_date"].dt.to_period("Q").astype(str)

    cohorts = (
        df.groupby("join_cohort")
        .agg(
            total_members=("contact_id", "count"),
            still_active=("status", lambda s: (s == "Active").sum()),
        )
        .reset_index()
    )
    cohorts["retention_pct"] = (
        (cohorts["still_active"] / cohorts["total_members"] * 100).round(1)
    )
    return cohorts.sort_values("join_cohort").reset_index(drop=True)


def segment_mix(df: pd.DataFrame) -> pd.DataFrame:
    """Breakdown of member types as percentage of total.

    Returns: member_type, count, percentage
    """
    counts = df["member_type"].value_counts().reset_index()
    counts.columns = ["member_type", "count"]
    counts["percentage"] = (counts["count"] / counts["count"].sum() * 100).round(1)
    return counts.sort_values("count", ascending=False).reset_index(drop=True)


def avg_tenure(df: pd.DataFrame) -> float:
    """Average months since join_date across all active members."""
    df = _ensure_dates(df)
    active = df[df["status"] == "Active"]
    if active.empty:
        return 0.0
    tenure_days = (TODAY - active["join_date"]).dt.days
    return round(float(tenure_days.mean() / 30.44), 1)


def volunteer_rate(df: pd.DataFrame) -> dict:
    """Volunteer rate among active members.

    Returns dict: volunteer_count, active_count, volunteer_rate_pct
    """
    active = df[df["status"] == "Active"]
    vol_count = int((active["is_volunteer"] == "Yes").sum())
    active_count = len(active)
    rate = round(vol_count / active_count * 100, 1) if active_count > 0 else 0.0
    return {
        "volunteer_count": vol_count,
        "active_count": active_count,
        "volunteer_rate_pct": rate,
    }
