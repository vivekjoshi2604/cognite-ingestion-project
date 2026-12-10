
import json
import os
from datetime import datetime, timezone
from uuid import uuid4

EXECUTION_FILE = "data/pipeline_runs.json"


def start_execution():
    execution = {
        "execution_id": str(uuid4()),
        "pipeline_name": "cognite_ingestion_pipeline",
        "status": "RUNNING",
        "start_time": datetime.now(timezone.utc).isoformat(),
        "end_time": None,
        "total_records": 0,
        "successful_machines": 0,
        "failed_machines": 0,
        "datapoints_inserted": 0
    }

    return execution


def finish_execution(execution):
    execution["end_time"] = datetime.now(timezone.utc).isoformat()

    if execution["status"] == "RUNNING":
        execution["status"] = "SUCCESS"

    os.makedirs("data", exist_ok=True)

    if os.path.exists(EXECUTION_FILE):
        with open(EXECUTION_FILE, "r") as file:
            executions = json.load(file)
    else:
        executions = []

    executions.append(execution)

    with open(EXECUTION_FILE, "w") as file:
        json.dump(executions, file, indent=4)

    print("Execution metadata saved successfully.")
