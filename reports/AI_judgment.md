# AI Judgment

## Where AI Helped

I used ChatGPT to understand the business requirements, develop the Python data-cleaning pipeline, design SQL queries, implement statistical tests, calculate contribution margins and build the Streamlit dashboard.

## How I Validated AI Outputs

- Compared raw and cleaned record counts at every cleaning stage.
- Verified that 3,702 duplicate order rows were removed.
- Confirmed that 102,224 raw timestamps were in UTC.
- Checked that 896 store-nights reconciled with INR 2,060,800 in fixed store costs.
- Cross-checked the business metrics using SQL queries and dashboard outputs.
- Executed the Python scripts and reviewed their outputs.

## Where AI Was Wrong

The initial AI-generated unit economics code used `DataFrame.rename()` with `inplace=True`. My installed Pandas version reported a deprecation warning.

I corrected the code by assigning the renamed DataFrame back to the variable and reran the program. The warning disappeared and contribution margin results remained unchanged.

## Final Judgment

AI accelerated implementation, but its suggestions required testing and validation. The final business conclusions were based on the actual dataset rather than unsupported AI-generated assumptions.