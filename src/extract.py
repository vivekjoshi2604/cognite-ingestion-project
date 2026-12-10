
import pandas as pd
from logger_config import logger

def extract_data(file_path):

    try:
        logger.info("Pipeline started")

        logger.info("Starting data extraction")

        df = pd.read_csv(file_path)

        logger.info(f"Successfully extracted {len(df)} records")

        if df.isnull().values.any():
            logger.warning("Some records are missing")

        logger.info("Data extraction completed")

        return df

    except FileNotFoundError:
        logger.error(f"File not found: {file_path}")
        raise

    except Exception:
        logger.exception("API request or extraction failed")
        raise


if __name__ == "__main__":

    from validate_data import validate_data

    df = extract_data("data/machine_readings.csv")

    valid_data, rejected_data = validate_data(df)

    # Save clean data
    valid_data.to_csv(
        "data/valid_readings.csv",
        index=False
    )

    # Save rejected data for investigation
    rejected_data.to_csv(
        "data/rejected_readings.csv",
        index=False
    )

    logger.info("Data validation and extraction completed")
