
import json
import os

from logger_config import logger
from mock_cognite_api import (
    insert_with_retry,
    verify_datapoints
)

DLQ_FILE = "data/dead_letter_queue.json"


def load_dlq():

    if not os.path.exists(DLQ_FILE):
        return []

    with open(DLQ_FILE, "r") as file:
        return json.load(file)


def save_dlq(records):

    with open(DLQ_FILE, "w") as file:
        json.dump(records, file, indent=4)


def retry_failed_records():

    logger.info("========== DLQ RETRY STARTED ==========")

    failed_records = load_dlq()

    if not failed_records:
        logger.info("DLQ is empty. No records to retry.")
        return

    recovered_count = 0
    pending_count = 0

    for record in failed_records:

        if record["status"] != "PENDING":
            continue

        logger.info(
            f"Retrying failed record: {record['failed_id']}"
        )

        record["retry_count"] += 1

        
        try:

            # Attempt to insert failed datapoints

            inserted = insert_with_retry(
                record["external_id"],
                record["datapoints"]
            )

            # Verify actual stored data

            is_verified = verify_datapoints(
                record["external_id"],
                record["datapoints"]
            )

            if is_verified:

                record["status"] = "RECOVERED"
                record["recovered_datapoints"] = inserted

                from datetime import datetime, timezone

                record["recovered_at"] = datetime.now(
                    timezone.utc
                ).isoformat()

                record["failure_reason"] = None

                recovered_count += 1

                logger.info(
                    f"Record recovered and verified: "
                    f"{record['failed_id']}"
                )

            else:

                record["status"] = "PENDING"
                record["failure_reason"] = (
                    "Data integrity verification failed"
                )

                pending_count += 1

                logger.error(
                    f"Data verification failed: "
                    f"{record['failed_id']}"
                )

        except Exception as error:

            record["status"] = "PENDING"
            record["failure_reason"] = str(error)

            pending_count += 1

            logger.error(
                f"DLQ retry failed: {record['failed_id']}. "
                f"Error: {error}"
            )

    save_dlq(failed_records)

    logger.info("========== DLQ RETRY SUMMARY ==========")
    logger.info(f"Recovered records: {recovered_count}")
    logger.info(f"Pending records: {pending_count}")

    logger.info("DLQ retry process completed.")


if __name__ == "__main__":
    retry_failed_records()
