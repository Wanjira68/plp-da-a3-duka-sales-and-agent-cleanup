
import pandas as pd
import numpy as np


def clean_agent_data(txns, agents):
    """
    Clean agent transaction data.

    Removes duplicate transactions, standardises transaction types,
    converts amounts and dates, imputes missing amounts, flags
    outliers and merges county information.

    Returns:
        clean_df: Cleaned transaction DataFrame.
        log: Dictionary recording cleaning actions.
    """

    clean = txns.copy()
    log = {}

    log["original_rows"] = len(clean)

    # 1. Remove duplicate transactions
    before = len(clean)

    clean = clean.drop_duplicates(
        subset="txn_id",
        keep="first"
    ).copy()

    log["duplicate_rows_removed"] = before - len(clean)

    # 2. Standardise transaction types
    clean["txn_type"] = (
        clean["txn_type"]
        .astype("string")
        .str.strip()
        .str.lower()
        .map({
            "deposit": "Deposit",
            "withdrawal": "Withdrawal"
        })
    )

    log["invalid_transaction_types"] = clean["txn_type"].isna().sum()

    # 3. Convert amounts to numeric
    clean["amount"] = pd.to_numeric(
        clean["amount"],
        errors="coerce"
    )

    # Flag missing and invalid amounts
    clean["amount_imputed"] = clean["amount"].isna()

    log["missing_amounts"] = int(clean["amount_imputed"].sum())

    # Impute missing amounts using the median
    median_amount = clean["amount"].median()

    clean["amount"] = clean["amount"].fillna(median_amount)

    # 4. Flag outliers using IQR
    q1 = clean["amount"].quantile(0.25)
    q3 = clean["amount"].quantile(0.75)
    iqr = q3 - q1

    lower_limit = q1 - 1.5 * iqr
    upper_limit = q3 + 1.5 * iqr

    clean["is_outlier"] = (
        (clean["amount"] < lower_limit) |
        (clean["amount"] > upper_limit)
    )

    log["outliers_flagged"] = int(clean["is_outlier"].sum())

    # 5. Standardise transaction dates
    clean["txn_date"] = pd.to_datetime(
        clean["txn_date"],
        errors="coerce"
    )

    log["invalid_dates"] = int(clean["txn_date"].isna().sum())

    clean["txn_date"] = clean["txn_date"].dt.strftime("%Y-%m-%d")

    # 6. Merge county information
    clean = clean.merge(
        agents[["agent_id", "county"]],
        on="agent_id",
        how="left",
        validate="many_to_one"
    )

    log["unknown_agent_transactions"] = int(
        clean["county"].isna().sum()
    )

    log["final_rows"] = len(clean)

    return clean, log

    return clean, log
