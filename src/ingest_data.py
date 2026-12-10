
import json
import os
import pandas as pd

from logger_config import logger
from mock_cognite_api import (
    create_timeseries,
    insert_with_retry
)

LOOKBACK_MINUTES = 10
WATERMARK_FILE = "data/watermark.json"


def load_watermark():

    if not os.path.exists(WATERMARK_FILE):
        return None

    with open(WATERMARK_FILE, "r") as file:
        watermark_data = json.load(file)

    return pd.to_datetime(
        watermark_data["last_timestamp"],
        utc=True
    )


def save_watermark(timestamp):

    os.makedirs("data", exist_ok=True)

    watermark_data = {
        "last_timestamp": timestamp.isoformat()
    }

    with open(WATERMARK_FILE, "w") as file:
        json.dump(watermark_data, file, indent=4)

    logger.info(f"Watermark updated: {timestamp}")


def ingest_data(file_path):

    logger.info("Starting incremental data ingestion")

    # STEP 1: Read CSV

    df = pd.read_csv(file_path)

    logger.info(f"CSV file being read: {file_path}")
    logger.info(f"Total records in CSV: {len(df)}")

    # STEP 2: Parse timestamps

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        format="mixed",
        utc=True,
        errors="coerce"
    )

    df = df.dropna(subset=["timestamp"])

    # STEP 3: Load watermark

    watermark = load_watermark()

    # STEP 4: Select records using lookback

    if watermark is not None:

        logger.info(f"Previous watermark: {watermark}")

        lookback_start = watermark - pd.Timedelta(
            minutes=LOOKBACK_MINUTES
        )

        new_data = df[
            df["timestamp"] >= lookback_start
        ].copy()

        logger.info(f"Lookback start: {lookback_start}")

        logger.info(
            f"Records selected for reprocessing: {len(new_data)}"
        )

    else:

        logger.info(
            "No previous watermark found. Performing initial load."
        )

        new_data = df.copy()

    # STEP 5: Check whether records exist

    if new_data.empty:

        logger.info("No new records found. Skipping ingestion.")
        return

    logger.info(f"Records to process: {len(new_data)}")

    # STEP 6: Track successful and failed machines

    total_inserted = 0

    successful_machines = []
    failed_machines = []

    for machine_id, machine_data in new_data.groupby("machine_id"):

        logger.info(f"Processing machine: {machine_id}")

        try:

            for measurement in ["temperature", "pressure"]:

                ts = create_timeseries(
                    machine_id,
                    measurement
                )

                datapoints = []

                for _, row in machine_data.iterrows():

                    timestamp_ms = int(
                        row["timestamp"].timestamp() * 1000
                    )

                    datapoints.append({
                        "timestamp": timestamp_ms,
                        "value": float(row[measurement])
                    })

                inserted = insert_with_retry(
                    ts["externalId"],
                    datapoints
                )

                total_inserted += inserted

            successful_machines.append(machine_id)

            logger.info(
                f"Machine processed successfully: {machine_id}"
            )

        except Exception as error:

            failed_machines.append(machine_id)

            logger.error(
                f"Machine processing failed: {machine_id}. "
                f"Error: {error}"
            )

    # STEP 7: Print ingestion summary

    logger.info("========== INGESTION SUMMARY ==========")

    logger.info(f"Successful machines: {successful_machines}")
    logger.info(f"Failed machines: {failed_machines}")

    logger.info(
        f"Total successful machines: {len(successful_machines)}"
    )

    logger.info(
        f"Total failed machines: {len(failed_machines)}"
    )

    logger.info(f"Total datapoints inserted: {total_inserted}")

    # STEP 8: Protect watermark

    if failed_machines:

        logger.error(
            "Some machines failed. Watermark will NOT be updated."
        )

        raise RuntimeError(
            f"Ingestion failed for machines: {failed_machines}"
        )

    # STEP 9: Update watermark only after all machines succeed

    latest_timestamp = new_data["timestamp"].max()

    save_watermark(latest_timestamp)

    logger.info("Incremental data ingestion completed")


# STEP 10: Pipeline-level error handling

def run_pipeline():

    try:

        logger.info("========== PIPELINE STARTED ==========")

        ingest_data("data/valid_readings.csv")

        logger.info(
            "========== PIPELINE COMPLETED SUCCESSFULLY =========="
        )

    except Exception as error:

        logger.exception(
            f"========== PIPELINE FAILED: {error} =========="
        )

        raise


if __name__ == "__main__":

    run_pipeline()
