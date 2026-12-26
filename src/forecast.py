import pandas as pd
import numpy as np
from pathlib import Path

# Load data
orders = pd.read_parquet(
    "data/processed/enriched_orders.parquet"
)

customers = pd.read_csv(
    "data/raw/experiment_assignment.csv"
)

Path("reports").mkdir(exist_ok=True)

# Post-launch night orders
night = orders[
    (orders["since_launch"] == 1)
    & (orders["band"] == "Night")
].copy()

# BONUS 1: Daytime customer behaviour

customers["customer_type"] = np.where(
    customers["customer_id"].isin(night["customer_id"]),
    "Night Adopter",
    "Non-Adopter"
)

pre_day = orders[
    (orders["since_launch"] == 0)
    & (orders["band"] == "Day")
].groupby("customer_id").size()

post_day = orders[
    (orders["since_launch"] == 1)
    & (orders["band"] == "Day")
].groupby("customer_id").size()

customers["pre_day_orders"] = (
    customers["customer_id"].map(pre_day).fillna(0)
)

customers["post_day_orders"] = (
    customers["customer_id"].map(post_day).fillna(0)
)

daytime = customers.groupby("customer_type").agg(
    users=("customer_id", "size"),
    pre_day_orders_per_user=("pre_day_orders", "mean"),
    post_day_orders_per_user=("post_day_orders", "mean")
).reset_index()

daytime["change"] = (
    daytime["post_day_orders_per_user"]
    - daytime["pre_day_orders_per_user"]
)

daytime.to_csv(
    "reports/daytime_bonus.csv",
    index=False
)

print("\n--- Daytime Behaviour Analysis ---")
print(daytime.to_string(index=False))


# BONUS 2: Four-week night demand forecast

night["order_date"] = pd.to_datetime(
    night["order_date"]
).dt.normalize()

daily = night.groupby("order_date").size()

dates = pd.date_range(
    "2026-09-28",
    "2026-11-22"
)

daily = daily.reindex(
    dates, fill_value=0
).rename("actual").rename_axis(
    "order_date"
).reset_index()

daily["weekday"] = daily["order_date"].dt.day_of_week

# Train on first six weeks
train = daily[
    daily["order_date"] < "2026-11-09"
]

# Test on last two weeks
test = daily[
    daily["order_date"] >= "2026-11-09"
].copy()

weekday_average = train.groupby(
    "weekday"
)["actual"].mean()

test["prediction"] = test["weekday"].map(
    weekday_average
)

# Model evaluation
mae = (
    test["actual"] - test["prediction"]
).abs().mean()

nonzero = test["actual"] > 0

mape = (
    (
        test.loc[nonzero, "actual"]
        - test.loc[nonzero, "prediction"]
    ).abs()
    / test.loc[nonzero, "actual"]
).mean() * 100

# Train on all eight weeks
final_average = daily.groupby(
    "weekday"
)["actual"].mean()

# Predict next 28 days
future = pd.DataFrame({
    "order_date": pd.date_range(
        daily["order_date"].max() + pd.Timedelta(days=1),
        periods=28
    )
})

future["weekday"] = future[
    "order_date"
].dt.day_of_week

future["forecast"] = future["weekday"].map(
    final_average
)

future.to_csv(
    "reports/forecast.csv",
    index=False
)

test.to_csv(
    "reports/forecast_holdout.csv",
    index=False
)

validation = pd.DataFrame({
    "MAE": [mae],
    "MAPE": [mape],
    "forecast_total": [future["forecast"].sum()]
})

validation.to_csv(
    "reports/forecast_validation.csv",
    index=False
)

print("\n--- Forecast Evaluation ---")
print("MAE:", round(mae, 2))
print("MAPE:", round(mape, 2), "%")

print("\n--- Four Week Forecast ---")
print(future.to_string(index=False))

print(
    "\nTotal expected night orders:",
    round(future["forecast"].sum())
)

print("\nBonus analysis completed successfully!")