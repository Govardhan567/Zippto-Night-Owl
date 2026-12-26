import pandas as pd
import numpy as np
from pathlib import Path

# Load dataset
orders = pd.read_csv("data/raw/orders.csv")

# Store data quality information
audit = []

def record(issue, before, affected, after):
    audit.append({
        "issue": issue,
        "before": before,
        "affected_rows": affected,
        "after": after
    })

raw_count = len(orders)

print("Raw records:", raw_count)

# 1. Standardize city names
city_mapping = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram"
}

original_city = orders["city"].copy()

orders["city"] = (
    orders["city"]
    .str.strip()
    .str.lower()
    .map(city_mapping)
)

city_fixed = (
    original_city != orders["city"]
).sum()

assert orders["city"].notna().all()

record("City spelling", raw_count,
       city_fixed, len(orders))

# 2. Convert UTC timestamps into IST
utc_mask = orders["created_at"].str.endswith("Z")

utc_count = utc_mask.sum()

assert (
    utc_mask == orders["source_system"].eq("legacy_pos")
).all()

orders["created_ist"] = pd.to_datetime(
    orders["created_at"]
    .str.replace("T", " ", regex=False)
    .str.replace("Z", "", regex=False),
    format="%Y-%m-%d %H:%M:%S"
)

orders.loc[utc_mask, "created_ist"] += (
    pd.Timedelta(hours=5, minutes=30)
)

record("UTC timestamps", raw_count,
       utc_count, len(orders))

# 3. Remove duplicate orders
before = len(orders)

# Check that duplicate IDs agree after normalization
compare_columns = [
    col for col in orders.columns
    if col not in [
        "order_id", "created_at", "source_system"
    ]
]

duplicates = orders[
    orders.duplicated("order_id", keep=False)
]

conflicts = (
    duplicates.groupby("order_id")[compare_columns]
    .nunique(dropna=False)
    .gt(1)
    .any(axis=1)
)

assert not conflicts.any(), "Conflicting duplicates found"

orders = orders.drop_duplicates(
    subset=["order_id"]
).copy()

record("Duplicate orders", before,
       before - len(orders), len(orders))

# 4. Remove test orders
before = len(orders)

orders = orders[
    (orders["is_test"] == False)
    & (~orders["order_id"].str.startswith("T"))
].copy()

record("Test orders", before,
       before - len(orders), len(orders))

# 5. Remove cancelled orders
before = len(orders)

orders = orders[
    orders["status"] != "CANCELLED"
].copy()

record("Cancelled orders", before,
       before - len(orders), len(orders))

# 6. Handle refunds
refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

refunds["parent_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

refunds["refund_amount"] = -refunds["gmv"]

refund_summary = refunds.groupby(
    "parent_id"
)["refund_amount"].sum()

# Keep delivered orders
before = len(orders)

cleaned = orders[
    orders["status"] == "DELIVERED"
].copy()

assert refunds["parent_id"].isin(
    cleaned["order_id"]
).all()

cleaned["refund_amount"] = (
    cleaned["order_id"]
    .map(refund_summary)
    .fillna(0)
)

cleaned["net_gmv"] = (
    cleaned["gmv"] - cleaned["refund_amount"]
)

record("Refund adjustment rows", before,
       len(refunds), len(cleaned))

# 7. Handle missing values
cleaned["promo_code"] = (
    cleaned["promo_code"].fillna("NO_PROMO")
)

assert cleaned["delivered_minutes"].notna().all()

# 8. Create date and hour columns
cleaned["order_date"] = (
    cleaned["created_ist"].dt.normalize()
)

cleaned["hour"] = (
    cleaned["created_ist"].dt.hour
)

# 9. Classify Night and Day orders
cleaned["band"] = np.where(
    cleaned["hour"] < 4,
    "Night",
    "Day"
)

# 10. Identify post-launch orders
cleaned["since_launch"] = (
    cleaned["created_ist"] >=
    pd.Timestamp("2026-09-28")
).astype(int)

# 11. Calculate week number
cleaned["week"] = (
    (
        cleaned["order_date"] -
        pd.Timestamp("2026-08-03")
    ).dt.days // 7
) + 1

# 12. Calculate on-time delivery
cleaned["on_time"] = (
    cleaned["delivered_minutes"] <=
    cleaned["promised_minutes"]
).astype(int)

# 13. Save cleaned data
Path("data/processed").mkdir(
    parents=True, exist_ok=True
)

Path("reports").mkdir(
    parents=True, exist_ok=True
)

cleaned.to_csv(
    "data/processed/cleaned_orders.csv",
    index=False
)

# Save audit report
audit_df = pd.DataFrame(audit)

audit_df.to_csv(
    "reports/quality_audit.csv",
    index=False
)

print("\n--- Data Quality Report ---")
print(audit_df.to_string(index=False))

print("\nFinal cleaned records:", len(cleaned))

print("\nNight and Day Orders Since Launch:")

print(
    cleaned[cleaned["since_launch"] == 1]
    ["band"].value_counts()
)

print("\nData cleaning completed successfully!")