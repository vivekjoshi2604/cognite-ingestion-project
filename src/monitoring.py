
import json
from datetime import datetime, timezone
from pathlib import Path

EXECUTION_FILE = Path("data/pipeline_runs.json")
DLQ_FILE = Path("data/dead_letter_queue.json")
REPORT_FILE = Path("data/monitoring_report.json")


def load_json(file_path):
    if not file_path.exists():
        return []

    with open(file_path, "r") as file:
        return json.load(file)


def save_monitoring_report(report):
    report["generated_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    with open(REPORT_FILE, "w") as file:
        json.dump(report, file, indent=4)

    print(f"\nMonitoring report saved: {REPORT_FILE}")


def generate_monitoring_report():

    # Step 1: Load execution and DLQ data
    executions = load_json(EXECUTION_FILE)
    dlq_records = load_json(DLQ_FILE)

    # Step 2: Calculate execution metrics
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

    # Step 3: Calculate record metrics
    total_records = sum(
        run.get("total_records", 0)
        for run in executions
    )

    total_inserted = sum(
        run.get("datapoints_inserted", 0)
        for run in executions
    )

    # Step 4: Calculate DLQ metrics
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

    # Step 5: Calculate pipeline health
    if failure_rate >= 50 or pending_dlq > 5:
        health_status = "CRITICAL"

    elif failure_rate > 0 or pending_dlq > 0:
        health_status = "WARNING"

    else:
        health_status = "HEALTHY"

    # Step 6: Calculate execution duration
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

    # Step 7: Calculate machine-level failures
    machine_failures = {}

    for run in executions:

        if run["status"] == "FAILED":

            error_message = run.get("error", "")

            for machine_id in [
                "PUMP_001",
                "PUMP_002",
                "PUMP_003"
            ]:

                if machine_id in error_message:

                    machine_failures[machine_id] = (
                        machine_failures.get(machine_id, 0) + 1
                    )

    # Step 8: Prepare monitoring report
    report = {
        "total_runs": total_runs,
        "successful_runs": successful_runs,
        "failed_runs": failed_runs,
        "failure_rate": round(failure_rate, 2),
        "health_status": health_status,
        "total_records_processed": total_records,
        "total_datapoints_inserted": total_inserted,
        "pending_dlq": pending_dlq,
        "recovered_dlq": recovered_dlq,
        "total_retries": total_retries,
        "average_duration_seconds": round(
            average_duration, 3
        ),
        "machine_failures": machine_failures
    }

    # Step 9: Save report
    save_monitoring_report(report)

    # Step 10: Display report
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

    print(
        f"Average execution duration: "
        f"{average_duration:.3f} seconds"
    )

    print("\nMachine Failure Summary:")

    for machine_id, count in machine_failures.items():
        print(f"{machine_id}: {count} failed executions")

    print("================================================")


if __name__ == "__main__":
    generate_monitoring_report()
