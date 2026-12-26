import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide"
)

ROOT = Path(__file__).resolve().parent

# Load data
@st.cache_data
def load_data():
    return pd.read_parquet(
        ROOT / "data/processed/enriched_orders.parquet"
    )

orders = load_data()

def load_report(filename):
    return pd.read_csv(ROOT / "reports" / filename)

# Dashboard title
st.title("🌙 Zippto Night Owl")
st.caption("Data Analytics and Business Intelligence Dashboard")

# Sidebar filters
st.sidebar.header("Dashboard Filters")

period = st.sidebar.radio(
    "Select period",
    ["Since Launch", "All 16 Weeks"]
)

if period == "Since Launch":
    base = orders[orders["since_launch"] == 1]
else:
    base = orders

cities = st.sidebar.multiselect(
    "Select City",
    sorted(base["city"].unique()),
    default=sorted(base["city"].unique())
)

bands = st.sidebar.multiselect(
    "Select Hour Band",
    ["Day", "Night"],
    default=["Day", "Night"]
)

weeks = st.sidebar.multiselect(
    "Select Week",
    sorted(base["week"].unique()),
    default=sorted(base["week"].unique()),
    key=f"weeks_{period}"
)

groups = st.sidebar.multiselect(
    "Experiment Group",
    sorted(base["experiment_group"].unique()),
    default=sorted(base["experiment_group"].unique())
)

# Apply filters
filtered = base[
    base["city"].isin(cities)
    & base["band"].isin(bands)
    & base["week"].isin(weeks)
    & base["experiment_group"].isin(groups)
]

st.sidebar.info(
    "Night: 12 AM to 4 AM IST"
)

# Group-level summary
def summarize(data, keys):

    summary = data.groupby(keys).agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        aov=("gmv", "mean"),
        margin_per_order=("contribution_margin", "mean"),
        total_margin=("contribution_margin", "sum"),
        on_time_percentage=("on_time", "mean")
    ).reset_index()

    summary["on_time_percentage"] *= 100

    customer_counts = data.groupby(
        keys + ["customer_id"]
    ).size().reset_index(name="order_count")

    customer_counts["repeat"] = (
        customer_counts["order_count"] >= 2
    )

    repeat = (
        customer_counts.groupby(keys)["repeat"]
        .mean()
        .mul(100)
        .reset_index(name="repeat_rate")
    )

    return summary.merge(repeat, on=keys)

# Dashboard tabs
overview, economics, experiment, questions, quality, decision, bonus, ask_data = st.tabs([
    "Overview",
    "Unit Economics",
    "A/B Testing",
    "12 Business Questions",
    "Data Quality",
    "CFO Memo & AI",
    "Bonus Analysis",
    "Ask the Data"
])


# ---------------- OVERVIEW ----------------

with overview:

    st.subheader("Key Performance Indicators")

    if filtered.empty:
        st.warning("No orders match the selected filters.")

    else:

        repeat_rate = (
            filtered.groupby("customer_id")
            .size()
            .ge(2)
            .mean() * 100
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Orders",
            f"{len(filtered):,}"
        )

        col2.metric(
            "Total GMV",
            f"₹{filtered['gmv'].sum():,.0f}"
        )

        col3.metric(
            "Average Order Value",
            f"₹{filtered['gmv'].mean():.2f}"
        )

        col4, col5, col6 = st.columns(3)

        col4.metric(
            "Margin Per Order",
            f"₹{filtered['contribution_margin'].mean():.2f}"
        )

        col5.metric(
            "Repeat Rate",
            f"{repeat_rate:.2f}%"
        )

        col6.metric(
            "On-Time Delivery",
            f"{filtered['on_time'].mean() * 100:.2f}%"
        )

        st.caption(
            "Repeat rate uses customers with two or more "
            "orders in the selected filter scope."
        )

        c1, c2 = st.columns(2)

        city_orders = summarize(
            filtered, ["city", "band"]
        )

        with c1:

            fig = px.bar(
                city_orders,
                x="city",
                y="orders",
                color="band",
                barmode="group",
                title="Orders by City and Hour Band"
            )

            st.plotly_chart(fig)

        with c2:

            band_orders = filtered.groupby(
                "band"
            ).size().reset_index(name="orders")

            fig = px.pie(
                band_orders,
                names="band",
                values="orders",
                title="Day vs Night Orders",
                hole=0.45
            )

            st.plotly_chart(fig)

        weekly = summarize(
            filtered, ["week", "band"]
        )

        fig = px.line(
            weekly,
            x="week",
            y="orders",
            color="band",
            markers=True,
            title="Weekly Order Trend"
        )

        st.plotly_chart(fig)

        # Drill-down feature
        st.subheader("Detailed Drill-Down")

        drill = st.selectbox(
            "Select breakdown",
            [
                "City",
                "Store",
                "Hour",
                "Week",
                "Experiment Group"
            ]
        )

        drill_options = {
            "City": ["city", "band"],
            "Store": ["city", "store_id"],
            "Hour": ["hour"],
            "Week": ["week", "band"],
            "Experiment Group": ["experiment_group"]
        }

        drill_data = summarize(
            filtered,
            drill_options[drill]
        )

        st.dataframe(
            drill_data.round(2),
            hide_index=True
        )

        st.download_button(
            "Download Filtered Summary",
            drill_data.to_csv(index=False),
            file_name="filtered_summary.csv",
            mime="text/csv"
        )

# ---------------- UNIT ECONOMICS ----------------

with economics:

    st.subheader("Contribution Margin Analysis")

    if filtered.empty:
        st.warning("Select filters that contain orders.")

    else:

        margin_summary = summarize(
            filtered, ["city", "band"]
        )

        fig = px.bar(
            margin_summary,
            x="city",
            y="margin_per_order",
            color="band",
            barmode="group",
            title="Margin Per Order by City",
            color_discrete_map={
                "Day": "#16a34a",
                "Night": "#ef4444"
            }
        )

        fig.add_hline(y=0)

        st.plotly_chart(fig)

        costs = filtered.groupby("band").agg(
            net_revenue=("net_revenue", "mean"),
            rider_cost=("rider_cost", "mean"),
            packaging_cost=("packaging_cost", "mean"),
            store_cost=("store_cost", "mean"),
            margin=("contribution_margin", "mean")
        ).reset_index()

        st.dataframe(costs.round(2), hide_index=True)

        hourly = summarize(
            filtered, ["city", "hour"]
        )

        fig = px.line(
            hourly,
            x="hour",
            y="margin_per_order",
            color="city",
            markers=True,
            title="Hourly Contribution Margin"
        )

        fig.add_hline(y=0)

        st.plotly_chart(fig)

    st.caption(
        "Net revenue = 22% × (GMV − discount) "
        "+ delivery fee. Margin subtracts rider, "
        "packaging and allocated store costs."
    )

    st.subheader("Complete Night Store Cost")

    store_nights = load_report("store_nights.csv")

    st.metric(
        "Total Post-Launch Store Cost",
        f"₹{store_nights['fixed_cost'].sum():,.0f}"
    )

    st.dataframe(
        store_nights,
        hide_index=True
    )

# ---------------- A/B TESTING ----------------

with experiment:

    st.subheader("Free Delivery vs Control")

    st.caption(
        "This section uses the complete assigned-user population "
        "and is independent of the sidebar filters."
    )

    results = load_report(
        "experiment_results.csv"
    )

    st.dataframe(
        results,
        hide_index=True
    )

    st.subheader("Randomization Checks")

    st.dataframe(
        load_report("randomization_checks.csv"),
        hide_index=True
    )

    weekly = load_report(
        "weekly_experiment.csv"
    )

    metric = st.selectbox(
        "Select Experiment Metric",
        weekly["metric"].unique()
    )

    selected = weekly[
        weekly["metric"] == metric
    ]

    fig = px.line(
        selected,
        x="week",
        y=["free_delivery", "control"],
        markers=True,
        title="Weekly Experiment Performance"
    )

    st.plotly_chart(fig)

    selected = selected.copy()

    selected["upper_error"] = (
        selected["ci_upper"] - selected["difference"]
    )

    selected["lower_error"] = (
        selected["difference"] - selected["ci_lower"]
    )

    fig = px.scatter(
        selected,
        x="week",
        y="difference",
        error_y="upper_error",
        error_y_minus="lower_error",
        title="Treatment Effect with 95% Confidence Intervals"
    )

    fig.add_hline(y=0)

    st.plotly_chart(fig)

    st.subheader("Novelty Effect Test")

    st.dataframe(
        load_report("novelty_test.csv"),
        hide_index=True
    )

# ---------------- BUSINESS QUESTIONS ----------------

with questions:

    st.subheader("12 Business Questions and SQL Answers")

    answers = load_report("answer_table.csv")

    for _, row in answers.iterrows():

        with st.expander(row["question"]):

            st.text(row["answer"])

            st.code(
                row["query"],
                language="sql"
            )

    st.download_button(
        "Download Answer Table",
        answers.to_csv(index=False),
        file_name="answer_table.csv",
        mime="text/csv"
    )

# ---------------- DATA QUALITY ----------------

with quality:

    st.subheader("Data Cleaning Audit")

    audit = load_report("quality_audit.csv")

    st.dataframe(
        audit,
        hide_index=True
    )

    st.success(
        "340,249 raw rows cleaned into "
        "316,981 delivered orders."
    )

    st.caption(
        "City and timezone corrections do not remove rows. "
        "Refund rows are linked to their original deliveries."
    )
with decision:

    st.subheader("CFO Recommendation")

    st.warning(
        "Replace blanket free delivery with targeted offers "
        "and optimize night-store operating costs."
    )

    st.write("Night margin per order: -₹21.52")
    st.write("Day margin per order: ₹97.17")
    st.write("Free delivery order frequency lift: 14.85%")

    memo_path = ROOT / "reports/CFO_memo.pdf"

    if memo_path.exists():

        st.download_button(
            "Download CFO Memo",
            data=memo_path.read_bytes(),
            file_name="CFO_memo.pdf",
            mime="application/pdf"
        )

    st.subheader("AI Judgment")

    ai_path = ROOT / "reports/AI_judgment.md"

    if ai_path.exists():

        st.markdown(
            ai_path.read_text(encoding="utf-8")
        )

with bonus:

    st.header("Bonus Business Analysis")

    st.subheader("Daytime Customer Behaviour")

    daytime = load_report("daytime_bonus.csv")

    st.dataframe(daytime)

    fig = px.bar(
        daytime,
        x="customer_type",
        y=[
            "pre_day_orders_per_user",
            "post_day_orders_per_user"
        ],
        barmode="group",
        title="Daytime Orders Before and After Launch"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.info(
        "Night adopters and non-adopters have nearly "
        "identical post-launch daytime order frequency. "
        "This comparison does not establish causation."
    )

    st.divider()

    st.subheader("4-Week Night Demand Forecast")

    forecast = load_report("forecast.csv")
    validation = load_report("forecast_validation.csv")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Predicted Orders",
        f"{forecast['forecast'].sum():,.0f}"
    )

    c2.metric(
        "MAE",
        f"{validation['MAE'].iloc[0]:.2f}"
    )

    c3.metric(
        "MAPE",
        f"{validation['MAPE'].iloc[0]:.2f}%"
    )

    fig = px.line(
        forecast,
        x="order_date",
        y="forecast",
        markers=True,
        title="Predicted Night Orders - Next 28 Days"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(forecast)

    st.caption(
        "Forecast method: historical weekday average. "
        "Trained on six weeks and validated on two weeks, "
        "then refitted using all eight weeks."
    )

    st.download_button(
        "Download Forecast",
        data=forecast.to_csv(index=False),
        file_name="night_demand_forecast.csv",
        mime="text/csv"
    )
with ask_data:

    import re
    from difflib import get_close_matches

    st.header("Ask the Data")

    st.caption(
        "Ask business questions and get verified answers "
        "from the Zippto dataset."
    )

    answers = load_report("answer_table.csv")

    keywords = {
        "total delivered orders": 1,
        "net gmv by city": 2,
        "night order share": 3,
        "average order value": 4,
        "on time delivery": 5,
        "contribution margin": 6,
        "which city has the worst night margin": 7,
        "night repeat rate": 8,
        "refund rate": 9,
        "duplicate orders": 10,
        "utc timestamps": 11,
        "free delivery lift": 12
    }

    st.write("Example questions:")

    st.markdown("""
    - Total delivered orders
    - Contribution margin
    - Night repeat rate
    - Free delivery lift
    """)

    st.caption(
        "You can also enter Q1 to Q12. "
        "Answers use the original report scope, "
        "not the dashboard filters."
    )

    if "zippto_chat" not in st.session_state:
        st.session_state.zippto_chat = []

    def get_answer(question):

        question = question.lower().strip().rstrip("?")

        match = re.fullmatch(r"q\s*(\d+)", question)

        if match:
            number = int(match.group(1))

        elif question in keywords:
            number = keywords[question]

        else:
            matches = get_close_matches(
                question,
                list(keywords.keys()),
                n=1,
                cutoff=0.75
            )

            number = keywords[matches[0]] if matches else None

        if number is not None and 1 <= number <= 12:

            row = answers.iloc[number - 1]

            return (
                str(row["answer"]),
                str(row["query"])
            )

        return (
            "I could not match your question. "
            "Please try one of the example questions "
            "or enter Q1 to Q12.",
            None
        )

    for message in st.session_state.zippto_chat:

        with st.chat_message(message["role"]):

            st.text(message["content"])

            if message.get("query"):
                with st.expander("View SQL Query"):
                    st.code(
                        message["query"],
                        language="sql"
                    )

    prompt = st.chat_input(
        "Ask a question about Zippto..."
    )

    if prompt:

        st.session_state.zippto_chat.append({
            "role": "user",
            "content": prompt
        })

        answer, query = get_answer(prompt)

        st.session_state.zippto_chat.append({
            "role": "assistant",
            "content": answer,
            "query": query
        })

        st.rerun()

    if st.button("Clear Chat"):

        st.session_state.zippto_chat = []

        st.rerun()    