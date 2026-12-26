import pandas as pd
import sqlite3
from pathlib import Path

# Load datasets
orders = pd.read_parquet(
    "data/processed/enriched_orders.parquet"
)

audit = pd.read_csv(
    "reports/quality_audit.csv"
)

assignments = pd.read_csv(
    "data/raw/experiment_assignment.csv"
)

# Convert datetime columns
orders["created_ist"] = orders["created_ist"].astype(str)
orders["order_date"] = orders["order_date"].astype(str)

# Create SQLite database
connection = sqlite3.connect(
    "data/processed/zippto.db"
)

# Create orders table
orders.to_sql(
    "orders",
    connection,
    if_exists="replace",
    index=False
)

# Create audit table
audit.to_sql(
    "audit",
    connection,
    if_exists="replace",
    index=False
)

# Create experiment assignments table
assignments.to_sql(
    "assignments",
    connection,
    if_exists="replace",
    index=False
)

print("Database created successfully!")

# Read SQL queries
sql_text = Path("sql/answers.sql").read_text(
    encoding="utf-8"
)

queries = [
    query.strip()
    for query in sql_text.split(";")
    if query.strip()
]

answer_table = []

# Execute each SQL query
for question in queries:

    lines = question.splitlines()

    title = lines[0].lstrip("- ").strip()

    query = "\n".join(lines[1:]) + ";"

    result = pd.read_sql_query(
        query, connection
    )

    print("\n" + title)
    print(result.to_string(index=False))

    answer_table.append({
        "question": title,
        "answer": result.to_string(index=False),
        "query": query
    })

# Save all answers
pd.DataFrame(answer_table).to_csv(
    "reports/answer_table.csv",
    index=False
)

connection.close()

print("\nAll 12 questions completed successfully!")