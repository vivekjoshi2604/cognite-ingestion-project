
import json
import os
import pandas as pd

from dead_letter_queue import save_failed_record
from logger_config import logger
from mock_cognite_api import (
    create_timeseries,
    insert_with_retry
)
from execution_tracker import (
    start_execution,
    finish_execution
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


def ingest_data(file_path, execution):

    logger.info("Starting incremental data ingestion")

    # STEP 1: Read CSV

    df = pd.read_csv(file_path)

    logger.info(f"CSV file being read: {file_path}")
    logger.info(f"Total records in CSV: {len(df)}")

    execution["total_records"] = len(df)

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

        machine_failed = False

    for measurement in ["temperature", "pressure"]:

        # Prepare datapoints first so they are available
        # even if Time Series creation or insertion fails.

        datapoints = []

        for _, row in machine_data.iterrows():

            timestamp_ms = int(
                row["timestamp"].timestamp() * 1000
            )

            datapoints.append({
                "timestamp": timestamp_ms,
                "value": float(row[measurement])
            })

        try:

            ts = create_timeseries(
                machine_id,
                measurement
            )

            inserted = insert_with_retry(
                ts["externalId"],
                datapoints
            )

            total_inserted += inserted

        except Exception as error:

            machine_failed = True

            logger.error(
                f"Measurement failed: {machine_id}_{measurement}. "
                f"Error: {error}"
            )

            # Save failed measurement to DLQ

            save_failed_record(
                machine_id,
                measurement,
                datapoints,
                error
            )

    if machine_failed:

        failed_machines.append(machine_id)

        logger.error(
            f"Machine processing failed: {machine_id}"
        )

    else:

        successful_machines.append(machine_id)

        logger.info(
            f"Machine processed successfully: {machine_id}"
        )

    # STEP 7: Update execution metrics

    execution["successful_machines"] = len(successful_machines)
    execution["failed_machines"] = len(failed_machines)
    execution["datapoints_inserted"] = total_inserted

    # STEP 8: Print ingestion summary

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

    # STEP 9: Protect watermark

    if failed_machines:

        logger.error(
            "Some machines failed. Watermark will NOT be updated."
        )

        raise RuntimeError(
            f"Ingestion failed for machines: {failed_machines}"
        )

    # STEP 10: Update watermark

    latest_timestamp = new_data["timestamp"].max()

    save_watermark(latest_timestamp)

    logger.info("Incremental data ingestion completed")


# STEP 11: Pipeline execution tracking

def run_pipeline():

    execution = start_execution()

    try:

        logger.info("========== PIPELINE STARTED ==========")

        ingest_data(
            "data/valid_readings.csv",
            execution
        )

        execution["status"] = "SUCCESS"

        logger.info(
            "========== PIPELINE COMPLETED SUCCESSFULLY =========="
        )

    except Exception as error:

        execution["status"] = "FAILED"
        execution["error"] = str(error)

        logger.exception(
            f"========== PIPELINE FAILED: {error} =========="
        )

        raise

    finally:

        finish_execution(execution)


if __name__ == "__main__":

    run_pipeline()
