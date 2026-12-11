
import json
from datetime import datetime
from pathlib import Path

EXECUTION_FILE = Path("data/pipeline_runs.json")
DLQ_FILE = Path("data/dead_letter_queue.json")


def load_json(file_path):
    if not file_path.exists():
        return []

    with open(file_path, "r") as file:
        return json.load(file)


def generate_monitoring_report():
    executions = load_json(EXECUTION_FILE)
    machine_failures = {}

    for run in executions:
        if run["status"] == "FAILED":
            error_message = run.get("error", "")

            for machine_id in ["PUMP_001", "PUMP_002", "PUMP_003"]:
                if machine_id in error_message:
                    machine_failures[machine_id] = (
                        machine_failures.get(machine_id, 0) + 1
                )
    dlq_records = load_json(DLQ_FILE)

    total_runs = len(executions)

    successful_runs = sum(
        1 for run in executions
        if run["status"] == "SUCCESS"
    )

    failed_runs = sum(
        1 for run in executions
        if run["status"] == "FAILED"
    )
    failure_rate = (
    (failed_runs / total_runs) * 100
    if total_runs > 0 else 0
    )

    if failure_rate >= 50 or pending_dlq > 5:
        health_status = "CRITICAL"

    elif failure_rate > 0 or pending_dlq > 0:
        health_status = "WARNING"

    else:
        health_status = "HEALTHY"

    total_records = sum(
        run.get("total_records", 0)
        for run in executions
    )

    total_inserted = sum(
        run.get("datapoints_inserted", 0)
        for run in executions
    )

    pending_dlq = sum(
        1 for record in dlq_records
        if record["status"] == "PENDING"
    )

    recovered_dlq = sum(
        1 for record in dlq_records
        if record["status"] == "RECOVERED"
    )

    total_retries = sum(
        record.get("retry_count", 0)
        for record in dlq_records
    )

    durations = []

    for run in executions:
        if run.get("start_time") and run.get("end_time"):
            start = datetime.fromisoformat(run["start_time"])
            end = datetime.fromisoformat(run["end_time"])

            duration = (end - start).total_seconds()
            durations.append(duration)

    average_duration = (
        sum(durations) / len(durations)
        if durations else 0
    )

    print("\n========== PIPELINE MONITORING REPORT ==========")

    print(f"Total pipeline runs: {total_runs}")
    print(f"Successful runs: {successful_runs}")
    print(f"Failed runs: {failed_runs}")
    print(f"Pipeline failure rate: {failure_rate:.2f}%")
    print(f"Pipeline health: {health_status}")

    print(f"Total records processed across runs: {total_records}")
    print(f"Total datapoints inserted: {total_inserted}")

    print(f"Pending DLQ records: {pending_dlq}")
    print(f"Recovered DLQ records: {recovered_dlq}")
    print(f"Total DLQ retry attempts: {total_retries}")

    print(f"Average execution duration: {average_duration:.3f} seconds")

    print("\nMachine Failure Summary:")

    for machine_id, count in machine_failures.items():
        print(f"{machine_id}: {count} failed executions")

    print("================================================")


if __name__ == "__main__":
    generate_monitoring_report()
