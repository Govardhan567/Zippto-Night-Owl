# Zippto Night Owl

## Project Overview

An end-to-end data analytics project evaluating the
profitability, customer behaviour, and experimental
impact of Zippto's midnight-to-4 AM delivery programme.

Built for India AI Open - Round 2
Data Analyst (Gen AI).

## Tech Stack

- Python
- Pandas
- NumPy
- SciPy
- SQLite
- SQL
- Streamlit
- Plotly
- ReportLab

## Key Findings

| Metric | Result |
|---|---:|
| Cleaned delivered orders | 316,981 |
| Night order share | 16.89% |
| Day margin per order | INR 97.17 |
| Night margin per order | INR -21.52 |
| Night repeat rate | 85.72% |
| Free delivery frequency lift | 14.85% |
| Four-week demand forecast | 14,672 orders |
| Forecast MAPE | 4.76% |

## Features

- Data cleaning and quality audit
- UTC to IST timestamp conversion
- City and hour-band unit economics
- Twelve business questions with SQL queries
- A/B experiment analysis
- Randomization and novelty-effect testing
- Interactive Streamlit dashboard
- CFO recommendation memo
- AI judgment documentation
- Daytime customer behaviour analysis
- Four-week demand forecast
- Rule-based data chatbot

## Project Structure

```text
Zippto-Night-Owl/
├── data/
│   ├── raw/
│   └── processed/
├── src/
├── sql/
├── reports/
├── app.py
├── requirements.txt
└── README.md
```

## Setup Instructions

Install dependencies:

```bash
pip install -r requirements.txt
```

Download the official dataset and extract it into
`data/raw/`.

[Official Dataset](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip)

Run the analytics pipeline:

```bash
python src/data_inspection.py
python src/data_cleaning.py
python src/unit_economics.py
python src/sql_analysis.py
python src/experiment.py
python src/forecast.py
python src/generate_report.py
python src/build_full_report.py
```

Run the dashboard:

```bash
streamlit run app.py
```

## Reports

- [Full Analytics Report](reports/report.pdf)
- [CFO Memo](reports/CFO_memo.pdf)
- [Business Questions and Answers](reports/answer_table.csv)
- [SQL Queries](sql/answers.sql)
- [AI Judgment](reports/AI_judgment.md)

## Business Recommendation

Replace blanket free delivery with targeted incentives
and optimize night-store operating costs before expanding.

## Limitations

- Daytime behaviour analysis is observational.
- Forecasts assume stable weekday demand.
- The chatbot supports predefined business questions.
- Long-term customer retention requires further study.