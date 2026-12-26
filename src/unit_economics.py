import pandas as pd
import numpy as np
import json

# 1. Load cleaned orders and supporting datasets
orders = pd.read_csv(
    "data/processed/cleaned_orders.csv",
    parse_dates=["order_date", "created_ist"]
)

stores = pd.read_csv("data/raw/stores.csv")

rider_costs = pd.read_csv(
    "data/raw/cost_rider_by_hour.csv"
)

assignments = pd.read_csv(
    "data/raw/experiment_assignment.csv"
)

# 2. Load cost sheet
with open("data/raw/cost_sheet.json") as file:
    costs = json.load(file)

gross_margin = costs["gross_margin_on_goods"]
packaging_cost = costs["packaging_cost_per_order"]
night_store_cost = costs[
    "night_store_cost_per_store_per_night_inr"
]

# 3. Join rider costs based on the hour
orders = orders.merge(
    rider_costs,
    on="hour",
    how="left",
    validate="many_to_one"
)

orders = orders.rename(
    columns={"rider_cost_per_order": "rider_cost"}
)

assert orders["rider_cost"].notna().all()

# 4. Calculate packaging cost and net revenue
orders["packaging_cost"] = packaging_cost

orders["net_revenue"] = (
    (orders["gmv"] - orders["discount"])
    * gross_margin
    + orders["delivery_fee"]
)

# 5. Identify night-enabled stores
night_stores = stores[
    stores["night_enabled"] == True
].copy()

# 6. Create a complete store-night calendar
launch_date = pd.Timestamp("2026-09-28")

dates = pd.date_range(
    start=launch_date,
    end="2026-11-22",
    freq="D"
)

calendar = pd.MultiIndex.from_product(
    [night_stores["store_id"], dates],
    names=["store_id", "order_date"]
).to_frame(index=False)

calendar = calendar.merge(
    night_stores[["store_id", "city"]],
    on="store_id",
    validate="many_to_one"
)

# 7. Count delivered night orders
night_orders = orders[
    (orders["band"] == "Night")
    & (orders["since_launch"] == 1)
].copy()

assert night_orders["store_id"].isin(
    night_stores["store_id"]
).all()

night_counts = night_orders.groupby(
    ["store_id", "order_date"]
).size().reset_index(name="order_count")

calendar = calendar.merge(
    night_counts,
    on=["store_id", "order_date"],
    how="left"
)

calendar["order_count"] = (
    calendar["order_count"].fillna(0)
)

# Every scheduled store-night has a fixed cost
calendar["fixed_cost"] = night_store_cost

calendar["week"] = (
    (
        calendar["order_date"] -
        pd.Timestamp("2026-08-03")
    ).dt.days // 7
) + 1

# 8. Allocate store cost to night orders
orders["store_cost"] = 0.0

active_calendar = calendar[
    calendar["order_count"] > 0
].copy()

active_calendar["cost_per_order"] = (
    active_calendar["fixed_cost"]
    / active_calendar["order_count"]
)

night_orders["row_index"] = night_orders.index

allocated = night_orders.merge(
    active_calendar[
        ["store_id", "order_date", "cost_per_order"]
    ],
    on=["store_id", "order_date"],
    how="left",
    validate="many_to_one"
)

assert allocated["cost_per_order"].notna().all()

orders.loc[
    allocated["row_index"], "store_cost"
] = allocated["cost_per_order"].to_numpy()

# 9. Include store-nights with zero orders
empty_nights = calendar[
    calendar["order_count"] == 0
]

for row in empty_nights.itertuples():

    mask = (
        (night_orders["store_id"] == row.store_id)
        & (night_orders["week"] == row.week)
    )

    if not mask.any():
        mask = (
            (night_orders["city"] == row.city)
            & (night_orders["week"] == row.week)
        )

    if not mask.any():
        mask = night_orders["city"] == row.city

    indexes = night_orders.index[mask]

    if len(indexes) == 0:
        raise ValueError("Cannot allocate store cost")

    orders.loc[indexes, "store_cost"] += (
        row.fixed_cost / len(indexes)
    )

# Verify total store cost
assert np.isclose(
    orders["store_cost"].sum(),
    calendar["fixed_cost"].sum()
)

# 10. Calculate contribution margin
orders["contribution_margin"] = (
    orders["net_revenue"]
    - orders["rider_cost"]
    - orders["packaging_cost"]
    - orders["store_cost"]
)

# Optional refund-adjusted margin sensitivity
orders["refund_adjusted_margin"] = (
    orders["contribution_margin"]
    - gross_margin * orders["refund_amount"]
)

# 11. Join experiment assignments
orders = orders.merge(
    assignments[
        ["customer_id", "experiment_group"]
    ],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

assert orders["experiment_group"].notna().all()

# 12. Analyze orders since launch
launch_orders = orders[
    orders["since_launch"] == 1
]

summary = launch_orders.groupby(
    ["city", "band"]
).agg(
    total_orders=("order_id", "count"),
    average_gmv=("gmv", "mean"),
    average_discount=("discount", "mean"),
    average_delivery_fee=("delivery_fee", "mean"),
    average_net_revenue=("net_revenue", "mean"),
    average_rider_cost=("rider_cost", "mean"),
    average_packaging_cost=("packaging_cost", "mean"),
    average_store_cost=("store_cost", "mean"),
    margin_per_order=("contribution_margin", "mean"),
    total_margin=("contribution_margin", "sum")
).reset_index()

# Hour-wise margin analysis
hourly_summary = launch_orders.groupby(
    ["city", "hour", "band"]
).agg(
    orders=("order_id", "count"),
    margin_per_order=("contribution_margin", "mean")
).reset_index()

# 13. Save files
orders.to_parquet(
    "data/processed/enriched_orders.parquet",
    index=False
)

summary.to_csv(
    "reports/unit_economics.csv",
    index=False
)

calendar.to_csv(
    "reports/store_nights.csv",
    index=False
)

hourly_summary.to_csv(
    "reports/hourly_unit_economics.csv",
    index=False
)

# 14. Display results
print("\n--- Unit Economics by City and Band ---")
print(summary.round(2).to_string(index=False))

print("\n--- Contribution Margin per Order ---")

print(
    launch_orders.groupby("band")[
        "contribution_margin"
    ].mean().round(2)
)

print("\nNight-enabled stores:", len(night_stores))

print("Total store-nights:", len(calendar))

print("Zero-order store-nights:", len(empty_nights))

print(
    "Total night store cost:",
    calendar["fixed_cost"].sum()
)

print("\nUnit Economics completed successfully!")