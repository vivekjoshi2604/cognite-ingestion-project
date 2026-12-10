
import json
import os
from datetime import datetime, timezone

DLQ_FILE = "data/dead_letter_queue.json"


def save_failed_record(machine_id, measurement, datapoints, error):
    os.makedirs("data", exist_ok=True)

    if os.path.exists(DLQ_FILE):
        with open(DLQ_FILE, "r") as file:
            failed_records = json.load(file)
    else:
        failed_records = []

    failed_record = {
        "failed_id": f"{machine_id}_{measurement}_{datetime.now(timezone.utc).timestamp()}",
        "machine_id": machine_id,
        "measurement": measurement,
        "external_id": f"{machine_id}_{measurement.upper()}",
        "datapoints": datapoints,
        "failure_reason": str(error),
        "failed_at": datetime.now(timezone.utc).isoformat(),
        "retry_count": 0,
        "status": "PENDING"
    }

    failed_records.append(failed_record)

    with open(DLQ_FILE, "w") as file:
        json.dump(failed_records, file, indent=4)

    print(f"Failed record saved to DLQ: {machine_id}_{measurement}")
