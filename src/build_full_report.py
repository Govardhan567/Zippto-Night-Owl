import pandas as pd
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"

styles = getSampleStyleSheet()
story = []


def paragraph(text):

    story.append(
        Paragraph(
            escape(str(text)).replace("\n", "<br/>"),
            styles["BodyText"]
        )
    )

    story.append(Spacer(1, 8))


def heading(text):

    story.append(Paragraph(text, styles["Heading1"]))
    story.append(Spacer(1, 8))


def add_table(df):

    df = df.copy()

    for col in df.select_dtypes(include="number").columns:
        df[col] = df[col].map(
            lambda x: "-" if pd.isna(x)
            else f"{x:.3e}" if 0 < abs(x) < 0.0001
            else f"{x:,.4f}".rstrip("0").rstrip(".")
        )

    data = [list(df.columns)] + df.astype(str).values.tolist()

    cells = [
        [
            Paragraph(escape(str(value)), styles["BodyText"])
            for value in row
        ]
        for row in data
    ]

    table = Table(
        cells,
        colWidths=[480 / len(df.columns)] * len(df.columns),
        repeatRows=1
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#DCE7F5")),

        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F1F5F9")]),

        ("GRID", (0, 0), (-1, -1),
         0.5, colors.lightgrey),

        ("VALIGN", (0, 0), (-1, -1), "TOP"),

        ("BOTTOMPADDING", (0, 0), (-1, -1), 8)
    ]))

    story.append(table)
    story.append(Spacer(1, 14))


def load(filename):

    return pd.read_csv(REPORTS / filename)


# TITLE PAGE

story.append(
    Paragraph("Zippto Night Owl", styles["Title"])
)

story.append(Spacer(1, 20))

heading("Business Analytics Report")

paragraph("India AI Open - Round 2")
paragraph("Data Analyst (Gen AI)")
paragraph("Analysis period: 3 August to 22 November 2026")
paragraph("Night delivery launch: 28 September 2026")

heading("Executive Summary")

paragraph(
    "Night delivery generates a negative contribution "
    "margin of INR 21.52 per order, compared with a "
    "positive day margin of INR 97.17 per order."
)

paragraph(
    "Free delivery increases night order frequency "
    "by 14.85%, but worsens contribution margin. "
    "The frequency improvement also declines over time."
)

heading("Recommendation")

paragraph(
    "Replace blanket free delivery with targeted offers. "
    "Optimize night-store costs and retest profitability "
    "before expanding the programme."
)

story.append(PageBreak())


# M1: DATA QUALITY

heading("1. Data Quality")

audit = load("quality_audit.csv")

add_table(audit)

paragraph(
    "Raw rows: 340,249. Final cleaned delivered orders: 316,981."
)

paragraph(
    "City aliases were standardized. UTC timestamps were "
    "converted to IST by adding 5 hours and 30 minutes "
    "before classifying night orders."
)

paragraph(
    "Duplicate order IDs were checked after normalization "
    "and removed. Test and cancelled orders were excluded."
)

paragraph(
    "Negative refund adjustment rows were linked to their "
    "original delivered orders using parent order IDs. "
    "They were not counted as separate deliveries."
)

paragraph(
    "Missing promo codes represent no promotion. "
    "Missing delivery durations were associated with "
    "non-delivered raw records."
)

story.append(PageBreak())


# M2: UNIT ECONOMICS

heading("2. Unit Economics")

paragraph(
    "Net GMV = GMV - refund amount."
)

paragraph(
    "Net revenue = 0.22 x (GMV - discount) + delivery fee, "
    "following the supplied cost sheet."
)

paragraph(
    "Contribution margin = Net revenue - rider cost "
    "- packaging cost - allocated night-store cost."
)

paragraph(
    "Packaging: INR 7 per order. Night rider cost: INR 58. "
    "Day rider cost varies by hour."
)

paragraph(
    "Night-store cost: INR 2,300 per enabled store per night. "
    "All 896 store-nights were included, costing INR 2,060,800. "
    "There were no zero-order store-nights in this dataset."
)

economics = load("unit_economics.csv")

add_table(economics[[
    "city",
    "band",
    "total_orders",
    "average_net_revenue",
    "margin_per_order",
    "total_margin"
]])

paragraph(
    "All four cities have negative night contribution "
    "margins. Hyderabad performs worst at INR -52.14 "
    "per night order."
)

story.append(PageBreak())


# M3: 12 BUSINESS QUESTIONS

heading("3. Business Questions and SQL Answers")

answers = load("answer_table.csv")

for _, row in answers.iterrows():

    story.append(
        Paragraph(
            escape(str(row["question"])),
            styles["Heading2"]
        )
    )

    paragraph("Answer:\n" + str(row["answer"]))

    paragraph("SQL Query:\n" + str(row["query"]))

    story.append(Spacer(1, 12))

story.append(PageBreak())


# M4: EXPERIMENT ANALYSIS

heading("4. A/B Experiment")

paragraph(
    "The analysis compares all 42,000 assigned customers, "
    "including users who placed zero night orders. "
    "This is the intention-to-treat approach."
)

results = load("experiment_results.csv")

add_table(results)

paragraph(
    "Order frequency increased significantly, but conversion "
    "and AOV did not show statistically significant changes "
    "at the 5% significance level."
)

paragraph(
    "Margin per assigned user worsened by approximately "
    "INR 19.17 under free delivery."
)

heading("Randomization Checks")

add_table(load("randomization_checks.csv"))

paragraph(
    "Assignment counts and city balance show no strong "
    "evidence of imbalance. Customer tenure has a statistically "
    "significant but small standardized difference."
)

heading("Weekly Novelty Effect")

weekly = load("weekly_experiment.csv")

add_table(weekly[[
    "week",
    "free_delivery",
    "control",
    "difference",
    "p_value"
]])

heading("Novelty Test")

add_table(load("novelty_test.csv"))

paragraph(
    "The treatment effect declines across weeks. By week 16, "
    "there is no statistically significant frequency lift. "
    "Long-term growth should not be assumed from early results."
)

story.append(PageBreak())


# M5: DASHBOARD

heading("5. Interactive Dashboard")

paragraph(
    "The Streamlit dashboard provides orders, GMV, AOV, "
    "contribution margin, repeat rate and on-time delivery."
)

paragraph(
    "Users can filter the Overview by period, city, hour band, "
    "week and experiment group. Drill-down tables and "
    "downloadable summaries are available."
)

paragraph(
    "Experiment, business questions and bonus reports retain "
    "their original analytical scope."
)


# M6: CFO DECISION

story.append(PageBreak())
heading("6. CFO Memo")

paragraph(
    "Recommendation: discontinue blanket free delivery "
    "and test targeted incentives."
)

paragraph("Evidence 1: Negative night margin of INR 21.52 per order.")
paragraph("Evidence 2: Frequency lift of 14.85%, but lower profitability.")
paragraph("Evidence 3: The frequency lift fades by week 16.")

paragraph(
    "Risks: experimental uncertainty, longer-term retention "
    "effects, store volume differences and cost assumptions. "
    "Track customer-level margin and retention in follow-up tests."
)


# M7: AI JUDGMENT

story.append(PageBreak())
heading("7. AI Judgment")

ai_file = REPORTS / "AI_judgment.md"

paragraph(ai_file.read_text(encoding="utf-8"))

story.append(PageBreak())


# BONUS ANALYSES

heading("8. Bonus Analysis")

heading("Daytime Customer Behaviour")

add_table(load("daytime_bonus.csv"))

paragraph(
    "Night adopters and non-adopters have nearly identical "
    "post-launch daytime order frequency. This observational "
    "comparison cannot establish causation."
)

heading("Four-Week Demand Forecast")

add_table(load("forecast_validation.csv"))

paragraph(
    "A weekday-average model trained on six weeks and tested "
    "on two weeks achieved MAE 23.40 orders and MAPE 4.76%."
)

paragraph(
    "After refitting on all eight weeks, the model predicts "
    "approximately 14,672 night orders between "
    "23 November and 20 December 2026."
)

paragraph(
    "Forecasts assume stable weekday demand and do not model "
    "unexpected events or promotional changes."
)

heading("Ask the Data")

paragraph(
    "A rule-based chatbot retrieves verified answers and SQL "
    "queries from the answer table. It supports the twelve "
    "business questions without generating new SQL or "
    "inventing numbers. It is not an LLM chatbot."
)

heading("Final Conclusion")

paragraph(
    "Night delivery has customer demand, but its current "
    "economics are unprofitable. Optimize costs and test "
    "targeted offers before further expansion."
)


# GENERATE PDF

doc = SimpleDocTemplate(
    str(REPORTS / "report.pdf"),
    pagesize=A4,
    rightMargin=40,
    leftMargin=40,
    topMargin=40,
    bottomMargin=40
)

doc.build(story)

print("Full project report generated successfully!")
print(REPORTS / "report.pdf")