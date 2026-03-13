# generate_data.py — Synthetic membership data generator (Phase 1)
# Generates a realistic 200-row CSV mirroring a Brevo CRM export for PMI-CWC.

import os
import random
from datetime import datetime, timedelta

import pandas as pd
from faker import Faker

fake = Faker("en_CA")
Faker.seed(42)
random.seed(42)

NUM_ROWS = 200

# --- Distribution targets ---
MEMBER_TYPE_WEIGHTS = {"Individual": 0.65, "Student": 0.25, "Retiree": 0.10}
STATUS_BASE_WEIGHTS = {"Active": 0.75, "Lapsed": 0.15, "Terminated": 0.05, "Grace Period": 0.05}
BC_CITIES = [
    "Vancouver", "Surrey", "Burnaby", "Richmond",
    "Coquitlam", "Langley", "Abbotsford", "Victoria",
]

TODAY = datetime(2026, 3, 13)


def random_date(start: datetime, end: datetime) -> datetime:
    """Return a random datetime between start and end."""
    delta = (end - start).days
    if delta <= 0:
        return start
    return start + timedelta(days=random.randint(0, delta))


def assign_member_types(n: int) -> list[str]:
    types = []
    for mtype, weight in MEMBER_TYPE_WEIGHTS.items():
        types.extend([mtype] * round(n * weight))
    # Fill any rounding gap
    while len(types) < n:
        types.append("Individual")
    random.shuffle(types)
    return types[:n]


def assign_status(member_type: str) -> str:
    """Assign status, with Students having higher lapse rates."""
    if member_type == "Student":
        weights = {"Active": 0.60, "Lapsed": 0.25, "Terminated": 0.08, "Grace Period": 0.07}
    else:
        weights = STATUS_BASE_WEIGHTS
    return random.choices(list(weights.keys()), weights=list(weights.values()), k=1)[0]


def generate_rows() -> list[dict]:
    member_types = assign_member_types(NUM_ROWS)
    rows = []

    for i in range(NUM_ROWS):
        mtype = member_types[i]
        status = assign_status(mtype)

        # --- join_date ---
        if mtype == "Retiree":
            # At least 5 years ago
            join_start = datetime(2018, 1, 1)
            join_end = datetime(2021, 3, 13)
        else:
            join_start = datetime(2022, 1, 1)
            join_end = datetime(2025, 12, 31)
        join_date = random_date(join_start, join_end)

        # --- chapter_join_date: 1–3 months after join_date ---
        chapter_join_date = join_date + timedelta(days=random.randint(30, 90))

        # --- renewal_date: 1 year after join_date, rolled forward annually ---
        renewal = join_date.replace(year=join_date.year + 1)
        while renewal < TODAY:
            renewal = renewal.replace(year=renewal.year + 1)
        renewal_date = renewal

        # --- lapse_date ---
        if status in ("Lapsed", "Terminated"):
            # Lapsed sometime between last renewal and today
            prev_renewal = renewal_date.replace(year=renewal_date.year - 1)
            lapse_date = random_date(prev_renewal, min(TODAY, renewal_date))
        else:
            lapse_date = None

        # --- is_volunteer ---
        if status == "Active" and mtype == "Individual" and random.random() < 0.30:
            is_volunteer = "Yes"
        else:
            is_volunteer = "No"

        # --- events_attended ---
        tenure_years = (TODAY - join_date).days / 365.25
        if is_volunteer == "Yes" or tenure_years >= 3:
            events_attended = random.randint(5, 10)
        elif status in ("Lapsed", "Terminated"):
            events_attended = random.randint(0, 3)
        else:
            events_attended = random.randint(0, 7)

        # --- last_activity_date ---
        if status == "Active":
            last_activity_date = random_date(TODAY - timedelta(days=90), TODAY)
        elif status == "Grace Period":
            last_activity_date = random_date(TODAY - timedelta(days=180), TODAY - timedelta(days=30))
        else:
            last_activity_date = random_date(TODAY - timedelta(days=365), TODAY - timedelta(days=90))

        # --- Brevo auto-fields ---
        added_time = join_date - timedelta(days=random.randint(0, 7))
        modified_time = random_date(last_activity_date, TODAY)

        # --- identity fields ---
        first_name = fake.first_name()
        last_name = fake.last_name()
        email = f"{first_name.lower()}.{last_name.lower()}@{fake.free_email_domain()}"

        rows.append({
            "contact_id": 100000 + i,
            "pmi_member_id": f"PMI{random.randint(1000000, 9999999)}",
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "member_type": mtype,
            "status": status,
            "join_date": join_date.strftime("%Y-%m-%d"),
            "chapter_join_date": chapter_join_date.strftime("%Y-%m-%d"),
            "renewal_date": renewal_date.strftime("%Y-%m-%d"),
            "lapse_date": lapse_date.strftime("%Y-%m-%d") if lapse_date else "",
            "last_activity_date": last_activity_date.strftime("%Y-%m-%d"),
            "region": random.choice(BC_CITIES),
            "is_volunteer": is_volunteer,
            "events_attended": events_attended,
            "added_time": added_time.strftime("%Y-%m-%d %H:%M:%S"),
            "modified_time": modified_time.strftime("%Y-%m-%d %H:%M:%S"),
        })

    return rows


def print_summary(df: pd.DataFrame) -> None:
    print("=" * 55)
    print("  SYNTHETIC DATA GENERATION SUMMARY")
    print("=" * 55)

    print(f"\nTotal rows generated: {len(df)}")

    print("\n--- Member Type Distribution ---")
    mt = df["member_type"].value_counts()
    for mtype in ["Individual", "Student", "Retiree"]:
        count = mt.get(mtype, 0)
        print(f"  {mtype:<12} {count:>4}  ({count / len(df) * 100:5.1f}%)")

    print("\n--- Status Distribution ---")
    st = df["status"].value_counts()
    for status in ["Active", "Lapsed", "Terminated", "Grace Period"]:
        count = st.get(status, 0)
        print(f"  {status:<14} {count:>4}  ({count / len(df) * 100:5.1f}%)")

    vol_count = (df["is_volunteer"] == "Yes").sum()
    print(f"\nis_volunteer = Yes: {vol_count}")

    missing_renewal = df["renewal_date"].isna().sum() + (df["renewal_date"] == "").sum()
    print(f"Rows with missing renewal_date: {missing_renewal}")

    print("\n" + "=" * 55)
    print("  Phase 1 complete — data/members.csv written")
    print("=" * 55)


def main() -> None:
    rows = generate_rows()
    df = pd.DataFrame(rows)

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "members.csv")
    df.to_csv(out_path, index=False)

    print_summary(df)


if __name__ == "__main__":
    main()
