
import json
import os
import time

from logger_config import logger

SIMULATE_FAILURE_COUNT = 0

MOCK_STORAGE = "data/mock_cognite_storage.json"


def create_timeseries(machine_id, measurement):

    external_id = f"{machine_id}_{measurement.upper()}"

    timeseries = {
        "externalId": external_id,
        "name": f"{machine_id} {measurement}",
        "isString": False,
        "isStep": False
    }

    logger.info(f"Time Series created: {external_id}")

    return timeseries


def insert_datapoints(external_id, datapoints):
    os.makedirs("data", exist_ok=True)

    global SIMULATE_FAILURE_COUNT

    if SIMULATE_FAILURE_COUNT > 0:

        SIMULATE_FAILURE_COUNT -= 1

        logger.error(
            "Simulated API failure. "
            f"Remaining failures: {SIMULATE_FAILURE_COUNT}"
        )

        raise Exception("Simulated API unavailable")

    if os.path.exists(MOCK_STORAGE):
        with open(MOCK_STORAGE, "r") as file:
            storage = json.load(file)
    else:
        storage = {}

    if external_id not in storage:
        storage[external_id] = []

    existing_timestamps = {
        point["timestamp"]
        for point in storage[external_id]
    }

    inserted_count = 0
    duplicate_count = 0

    for point in datapoints:

        if point["timestamp"] in existing_timestamps:
            duplicate_count += 1
            continue

        storage[external_id].append(point)
        existing_timestamps.add(point["timestamp"])
        inserted_count += 1

    with open(MOCK_STORAGE, "w") as file:
        json.dump(storage, file, indent=4)

    logger.info(
        f"Inserted {inserted_count} datapoints for {external_id}"
    )

    logger.info(
        f"Skipped {duplicate_count} duplicate datapoints for {external_id}"
    )

    return inserted_count


def insert_with_retry(external_id, datapoints, max_retries=3):

    for attempt in range(1, max_retries + 1):

        try:
            logger.info(
                f"Attempt {attempt} for {external_id}"
            )

            result = insert_datapoints(
                external_id,
                datapoints
            )

            return result

        except Exception as error:

            logger.error(
                f"Attempt {attempt} failed: {error}"
            )

            if attempt == max_retries:
                logger.error(
                    f"All retries failed for {external_id}"
                )
                raise

            wait_time = 2 ** (attempt - 1)

            logger.info(
                f"Retrying in {wait_time} seconds..."
            )

            time.sleep(wait_time)
