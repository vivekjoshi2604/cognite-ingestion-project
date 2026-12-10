
import pandas as pd
from logger_config import logger


def validate_data(df):

    logger.info("Starting data validation")

    required_columns = [
        "machine_id",
        "timestamp",
        "temperature",
        "pressure"
    ]

    # 1. Check required columns
    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    df = df.copy()

    # Store reasons why a record is rejected
    df["rejection_reason"] = ""

    # 2. Check missing values
    for col in required_columns:
        missing = df[col].isna() | (
            df[col].astype("string").str.strip() == ""
        )

        df.loc[missing, "rejection_reason"] += (
            f"{col} is missing; "
        )

    # 3. Convert numeric columns
    df["temperature"] = pd.to_numeric(
        df["temperature"], errors="coerce"
    )

    df["pressure"] = pd.to_numeric(
        df["pressure"], errors="coerce"
    )

    for col in ["temperature", "pressure"]:
        invalid_number = df[col].isna()

        df.loc[invalid_number, "rejection_reason"] += (
            f"{col} is not a valid number; "
        )

    # 4. Validate timestamp
    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce",
        utc=True
    )

    invalid_timestamp = df["timestamp"].isna()

    df.loc[invalid_timestamp, "rejection_reason"] += (
        "Invalid timestamp; "
    )

    # 5. Check sensor value ranges
    # These are example limits. Adjust them to your equipment.
    invalid_temperature = (
        (df["temperature"] < -50) |
        (df["temperature"] > 150)
    )

    df.loc[invalid_temperature, "rejection_reason"] += (
        "Temperature outside allowed range; "
    )

    invalid_pressure = (
        (df["pressure"] < 0) |
        (df["pressure"] > 100)
    )

    df.loc[invalid_pressure, "rejection_reason"] += (
        "Pressure outside allowed range; "
    )

    # 6. Identify duplicate records
    duplicate_rows = df.duplicated(
        subset=required_columns,
        keep="first"
    )

    df.loc[duplicate_rows, "rejection_reason"] += (
        "Duplicate record; "
    )

    # 7. Separate valid and rejected records
    valid_data = df[
        df["rejection_reason"] == ""
    ].drop(columns=["rejection_reason"])

    rejected_data = df[
        df["rejection_reason"] != ""
    ]

    logger.info(
        f"Validation completed: {len(valid_data)} valid records"
    )

    logger.warning(
        f"Rejected records: {len(rejected_data)}"
    )

    return valid_data, rejected_data
