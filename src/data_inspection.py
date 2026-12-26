import pandas as pd

# Load dataset
orders = pd.read_csv("data/raw/orders.csv")

print("\nFirst 5 Rows:")
print(orders.head())

print("\nDataset Shape:")
print(orders.shape)

print("\nColumn Names:")
print(orders.columns.tolist())

print("\nDataset Information:")
orders.info()

print("\nMissing Values:")
print(orders.isnull().sum())

print("\nExact Duplicate Rows:")
print(orders.duplicated().sum())

print("\nDuplicate Order IDs:")
print(orders.duplicated("order_id").sum())

print("\nCity Names:")
print(orders["city"].value_counts())

print("\nOrder Status:")
print(orders["status"].value_counts())

print("\nSource Systems:")
print(orders["source_system"].value_counts())