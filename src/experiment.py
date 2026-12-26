import pandas as pd
import numpy as np
from scipy import stats

# 1. Load datasets
orders = pd.read_parquet(
    "data/processed/enriched_orders.parquet"
)

assignments = pd.read_csv(
    "data/raw/experiment_assignment.csv"
)

customers = pd.read_csv(
    "data/raw/customers.csv"
)

# 2. Select night orders since launch
night_orders = orders[
    (orders["band"] == "Night")
    & (orders["since_launch"] == 1)
].copy()

# 3. Create customer-level data
def create_cohort(data):

    customer_metrics = data.groupby(
        "customer_id"
    ).agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        margin=("contribution_margin", "sum")
    ).reset_index()

    cohort = assignments.merge(
        customer_metrics,
        on="customer_id",
        how="left"
    )

    cohort[["orders", "gmv", "margin"]] = (
        cohort[["orders", "gmv", "margin"]]
        .fillna(0)
    )

    cohort["converted"] = (
        cohort["orders"] > 0
    ).astype(int)

    return cohort


# 4. Calculate statistical significance
def compare_groups(treatment, control):

    treatment = np.asarray(treatment, dtype=float)
    control = np.asarray(control, dtype=float)

    difference = treatment.mean() - control.mean()

    v1 = treatment.var(ddof=1) / len(treatment)
    v2 = control.var(ddof=1) / len(control)

    se = np.sqrt(v1 + v2)

    if se == 0:
        return difference, difference, difference, (
            1.0 if difference == 0 else 0.0
        )

    df = (v1 + v2) ** 2 / (
        v1 ** 2 / (len(treatment) - 1)
        + v2 ** 2 / (len(control) - 1)
    )

    critical = stats.t.ppf(0.975, df)

    lower = difference - critical * se
    upper = difference + critical * se

    p_value = stats.ttest_ind(
        treatment,
        control,
        equal_var=False
    ).pvalue

    return difference, lower, upper, p_value


# 5. Ratio metric confidence intervals
def ratio_comparison(treatment, control, column):

    def estimate(group):

        ratio = (
            group[column].sum()
            / group["orders"].sum()
        )

        influence = (
            group[column] - ratio * group["orders"]
        ) / group["orders"].mean()

        variance = (
            influence.var(ddof=1) / len(group)
        )

        return ratio, variance

    t_value, t_var = estimate(treatment)
    c_value, c_var = estimate(control)

    difference = t_value - c_value
    se = np.sqrt(t_var + c_var)

    lower = difference - 1.96 * se
    upper = difference + 1.96 * se

    p_value = (
        2 * stats.norm.sf(abs(difference / se))
        if se > 0 else 1.0
    )

    return (
        t_value, c_value, difference,
        lower, upper, p_value
    )


# 6. Calculate experiment metrics
def calculate_metrics(cohort):

    treatment = cohort[
        cohort["experiment_group"] == "free_delivery"
    ]

    control = cohort[
        cohort["experiment_group"] == "control"
    ]

    results = []

    metrics = {
        "Conversion (%)": "converted",
        "Orders per assigned user": "orders",
        "Margin per assigned user": "margin"
    }

    for metric, column in metrics.items():

        scale = 100 if column == "converted" else 1

        t = treatment[column] * scale
        c = control[column] * scale

        diff, lower, upper, p = compare_groups(t, c)

        results.append({
            "metric": metric,
            "free_delivery": t.mean(),
            "control": c.mean(),
            "difference": diff,
            "ci_lower": lower,
            "ci_upper": upper,
            "p_value": p
        })

    for metric, column in [
        ("AOV", "gmv"),
        ("Margin per order", "margin")
    ]:

        t, c, diff, lower, upper, p = (
            ratio_comparison(
                treatment, control, column
            )
        )

        results.append({
            "metric": metric,
            "free_delivery": t,
            "control": c,
            "difference": diff,
            "ci_lower": lower,
            "ci_upper": upper,
            "p_value": p
        })

    return pd.DataFrame(results)


# 7. Main experiment results
cohort = create_cohort(night_orders)

results = calculate_metrics(cohort)

results.to_csv(
    "reports/experiment_results.csv",
    index=False
)

print("\n--- Experiment Results ---")
print(results.to_string(index=False))

# 8. Check randomization
group_counts = assignments[
    "experiment_group"
].value_counts()

balance_p = stats.binomtest(
    int(group_counts["free_delivery"]),
    len(assignments),
    0.5
).pvalue

# City balance
customer_groups = assignments.merge(
    customers,
    on="customer_id",
    validate="one_to_one"
)

city_table = pd.crosstab(
    customer_groups["city"],
    customer_groups["experiment_group"]
)

city_p = stats.chi2_contingency(city_table).pvalue

balance = [{
    "check": "50:50 assignment balance",
    "free_delivery": group_counts["free_delivery"],
    "control": group_counts["control"],
    "p_value": balance_p,
    "standardized_difference": np.nan
}, {
    "check": "City balance",
    "free_delivery": np.nan,
    "control": np.nan,
    "p_value": city_p,
    "standardized_difference": np.nan
}]

# 9. Check pre-launch customer behavior
pre_orders = orders[
    orders["since_launch"] == 0
].groupby("customer_id").agg(
    pre_orders=("order_id", "count"),
    pre_gmv=("gmv", "sum")
)

customer_groups = customer_groups.join(
    pre_orders,
    on="customer_id"
).fillna({
    "pre_orders": 0,
    "pre_gmv": 0
})

customer_groups["tenure_days"] = (
    pd.Timestamp("2026-09-28")
    - pd.to_datetime(customer_groups["signup_date"])
).dt.days

for column in ["pre_orders", "pre_gmv", "tenure_days"]:

    t = customer_groups.loc[
        customer_groups["experiment_group"]
        == "free_delivery", column
    ]

    c = customer_groups.loc[
        customer_groups["experiment_group"]
        == "control", column
    ]

    diff, lower, upper, p = compare_groups(t, c)

    standardized = diff / np.sqrt(
        (t.var() + c.var()) / 2
    )

    balance.append({
        "check": column,
        "free_delivery": t.mean(),
        "control": c.mean(),
        "p_value": p,
        "standardized_difference": standardized
    })

balance_df = pd.DataFrame(balance)

balance_df.to_csv(
    "reports/randomization_checks.csv",
    index=False
)

print("\n--- Randomization Checks ---")
print(balance_df.to_string(index=False))

# 10. Weekly novelty analysis
weekly_results = []

for week in range(9, 17):

    week_orders = night_orders[
        night_orders["week"] == week
    ]

    week_cohort = create_cohort(week_orders)

    week_result = calculate_metrics(week_cohort)

    week_result["week"] = week

    weekly_results.append(week_result)

weekly = pd.concat(
    weekly_results,
    ignore_index=True
)

weekly.to_csv(
    "reports/weekly_experiment.csv",
    index=False
)

# 11. Test whether the treatment effect weakened
early = create_cohort(
    night_orders[night_orders["week"] <= 12]
).set_index("customer_id")

late = create_cohort(
    night_orders[night_orders["week"] >= 13]
).set_index("customer_id")

change = (
    late["orders"] - early["orders"]
) / 4

treatment_change = change[
    early["experiment_group"] == "free_delivery"
]

control_change = change[
    early["experiment_group"] == "control"
]

diff, lower, upper, p = compare_groups(
    treatment_change,
    control_change
)

novelty = pd.DataFrame([{
    "difference": diff,
    "ci_lower": lower,
    "ci_upper": upper,
    "p_value": p
}])

novelty.to_csv(
    "reports/novelty_test.csv",
    index=False
)

print("\n--- Weekly Frequency Analysis ---")

print(weekly[
    weekly["metric"] == "Orders per assigned user"
].to_string(index=False))

print("\n--- Novelty Test ---")
print(novelty.to_string(index=False))

print("\nExperiment analysis completed successfully!")