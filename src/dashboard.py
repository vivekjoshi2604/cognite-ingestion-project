
import json
import re
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Industrial DataOps Monitoring",
    page_icon="📊",
    layout="wide"
)

st.title("Industrial DataOps Monitoring Dashboard")
st.caption("Real-time-style monitoring of the local sensor ingestion pipeline")


# ============================================================
# 2. FILE PATHS AND CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

STORAGE_FILE = DATA_DIR / "mock_cognite_storage.json"
MONITORING_FILE = DATA_DIR / "monitoring_report.json"
PIPELINE_RUNS_FILE = DATA_DIR / "pipeline_runs.json"
DLQ_FILE = DATA_DIR / "dead_letter_queue.json"

EXPECTED_MACHINES = [
    "PUMP_001",
    "PUMP_002",
    "PUMP_003"
]

EXPECTED_MEASUREMENTS = [
    "TEMPERATURE",
    "PRESSURE"
]

EXPECTED_SENSORS = [
    f"{machine}_{measurement}"
    for machine in EXPECTED_MACHINES
    for measurement in EXPECTED_MEASUREMENTS
]

STALE_THRESHOLD_MINUTES = 30

TEMPERATURE_MIN = -50
TEMPERATURE_MAX = 150

PRESSURE_MIN = 0
PRESSURE_MAX = 100


# ============================================================
# 3. LOAD JSON FILES
# ============================================================

def load_json(file_path, default_value):
    try:
        if file_path.exists():
            with open(file_path, "r", encoding="utf-8") as file:
                return json.load(file)
        return default_value

    except (json.JSONDecodeError, OSError) as error:
        st.error(f"Could not load {file_path.name}: {error}")
        return default_value


storage = load_json(STORAGE_FILE, {})
monitoring_report = load_json(MONITORING_FILE, {})
pipeline_runs = load_json(PIPELINE_RUNS_FILE, [])
dlq_records = load_json(DLQ_FILE, [])


# Handle a dictionary or a list of pipeline executions
if isinstance(pipeline_runs, dict):
    pipeline_runs = pipeline_runs.get("runs", [])

if not isinstance(pipeline_runs, list):
    pipeline_runs = []


if isinstance(dlq_records, dict):
    dlq_records = dlq_records.get("records", [])

if not isinstance(dlq_records, list):
    dlq_records = []


# ============================================================
# 4. PREPARE SENSOR DATA
# ============================================================

sensor_records = []

for sensor_name, datapoints in storage.items():

    if not isinstance(datapoints, list):
        continue

    for point in datapoints:

        if not isinstance(point, dict):
            continue

        timestamp = point.get("timestamp")
        value = point.get("value")

        if timestamp is None or value is None:
            continue

        try:
            sensor_records.append({
                "sensor": sensor_name,
                "timestamp": pd.to_datetime(
                    timestamp,
                    unit="ms",
                    utc=True
                ),
                "value": float(value)
            })

        except (ValueError, TypeError, OverflowError):
            continue


df = pd.DataFrame(
    sensor_records,
    columns=["sensor", "timestamp", "value"]
)

if not df.empty:
    df = df.sort_values("timestamp")

df["measurement"] = (
    df["sensor"].str.split("_").str[-1]
    if not df.empty
    else pd.Series(dtype="object")
)


# ============================================================
# 5. SENSOR SUMMARY AND FRESHNESS
# ============================================================

now = pd.Timestamp.now(tz="UTC")

sensor_summary = []

for sensor_name in EXPECTED_SENSORS:

    sensor_data = (
        df[df["sensor"] == sensor_name]
        if not df.empty
        else pd.DataFrame()
    )

    if sensor_data.empty:

        sensor_summary.append({
            "Sensor": sensor_name,
            "Measurement": sensor_name.split("_")[-1],
            "Total Datapoints": 0,
            "Latest Reading": "No data",
            "Latest Value": None,
            "Age (minutes)": None,
            "Status": "NO DATA"
        })

        continue

    latest_row = sensor_data.sort_values(
        "timestamp"
    ).iloc[-1]

    latest_timestamp = latest_row["timestamp"]

    age_minutes = (
        now - latest_timestamp
    ).total_seconds() / 60

    if age_minutes > STALE_THRESHOLD_MINUTES:
        status = "STALE"
    else:
        status = "HEALTHY"

    sensor_summary.append({
        "Sensor": sensor_name,
        "Measurement": sensor_name.split("_")[-1],
        "Total Datapoints": len(sensor_data),
        "Latest Reading": latest_timestamp.strftime(
            "%Y-%m-%d %H:%M:%S UTC"
        ),
        "Latest Value": latest_row["value"],
        "Age (minutes)": round(age_minutes, 2),
        "Status": status
    })


summary_df = pd.DataFrame(sensor_summary)


# ============================================================
# 6. TOP KPI CALCULATIONS
# ============================================================

if not df.empty:

    last_30_minutes = now - pd.Timedelta(minutes=30)
    last_24_hours = now - pd.Timedelta(hours=24)

    datapoints_last_30m = int(
        (df["timestamp"] >= last_30_minutes).sum()
    )

    datapoints_last_24h = int(
        (df["timestamp"] >= last_24_hours).sum()
    )

else:
    datapoints_last_30m = 0
    datapoints_last_24h = 0


stale_tags = int(
    (summary_df["Status"] == "STALE").sum()
)

tags_with_no_data = int(
    (summary_df["Status"] == "NO DATA").sum()
)

tags_watched = len(EXPECTED_SENSORS)


# ============================================================
# 7. TOP SIX GRAFANA-STYLE KPI PANELS
# ============================================================

st.subheader("Sensor Monitoring Overview")

k1, k2, k3, k4, k5, k6 = st.columns(6)

k1.metric(
    "Datapoints Last 30 Min",
    f"{datapoints_last_30m:,}"
)

k2.metric(
    "Datapoints Last 24 Hours",
    f"{datapoints_last_24h:,}"
)

k3.metric(
    "Stale Tags",
    stale_tags
)

k4.metric(
    "Tags With No Data",
    tags_with_no_data
)

k5.metric(
    "Tags Watched",
    tags_watched
)

k6.metric(
    "About This Data",
    "Local Mock",
    help="This dashboard reads from the local mock Cognite storage JSON file."
)


# ============================================================
# 8. PIPELINE EXECUTION SUMMARY
# ============================================================

st.divider()
st.subheader("Pipeline Execution Summary")

total_runs = monitoring_report.get(
    "total_runs",
    len(pipeline_runs)
)

successful_runs = monitoring_report.get(
    "successful_runs",
    0
)

failed_runs = monitoring_report.get(
    "failed_runs",
    0
)

failure_rate = monitoring_report.get(
    "failure_rate",
    0
)

pending_dlq = monitoring_report.get(
    "pending_dlq",
    0
)

s1, s2, s3, s4 = st.columns(4)

s1.metric(
    "Total Runs",
    total_runs
)

s2.metric(
    "Failed Runs",
    failed_runs
)

s3.metric(
    "Failure Rate",
    f"{failure_rate}%"
)

s4.metric(
    "Pending DLQ",
    pending_dlq
)


# ============================================================
# 9. PIPELINE EXECUTION STATUS AND MACHINE FAILURE ANALYSIS
# ============================================================

st.divider()

left_chart, right_chart = st.columns(2)


# ------------------------------------------------------------
# 9A. PIPELINE EXECUTION STATUS
# ------------------------------------------------------------

with left_chart:

    st.subheader("Pipeline Execution Status")

    if pipeline_runs:

        status_counts = {}

        for run in pipeline_runs:

            status = str(
                run.get("status", "UNKNOWN")
            ).upper()

            status_counts[status] = (
                status_counts.get(status, 0) + 1
            )

        status_df = pd.DataFrame({
            "Status": list(status_counts.keys()),
            "Executions": list(status_counts.values())
        })

        fig_status = px.pie(
            status_df,
            names="Status",
            values="Executions",
            hole=0.55
        )

        fig_status.update_layout(
            height=350,
            margin=dict(l=10, r=10, t=30, b=10),
            legend_title_text="Execution Status"
        )

        st.plotly_chart(
            fig_status,
            width="stretch"
        )

    else:
        st.info("No pipeline execution history available.")


# ------------------------------------------------------------
# 9B. MACHINE FAILURE ANALYSIS
# ------------------------------------------------------------

with right_chart:

    st.subheader("Machine Failure Analysis")

    machine_failures = monitoring_report.get(
        "machine_failures",
        {}
    )

    machine_failure_df = pd.DataFrame({
        "Machine": EXPECTED_MACHINES,
        "Failures": [
            machine_failures.get(machine, 0)
            for machine in EXPECTED_MACHINES
        ]
    })

    fig_machine = px.bar(
        machine_failure_df,
        x="Machine",
        y="Failures",
        text="Failures"
    )

    fig_machine.update_layout(
        height=350,
        xaxis_title="Machine",
        yaxis_title="Failure Count",
        margin=dict(l=10, r=10, t=30, b=10)
    )

    st.plotly_chart(
        fig_machine,
        width="stretch"
    )


# ============================================================
# 10. SENSOR DETAILS
# ============================================================

st.divider()
st.subheader("Sensor Details")

if not summary_df.empty:

    st.dataframe(
        summary_df,
        width="stretch",
        hide_index=True
    )

else:
    st.info("No sensor information available.")


# ============================================================
# 11. SENSOR DATA QUALITY CHECKS
# ============================================================

# ------------------------------------------------------------
# 11A. OUT-OF-RANGE READINGS
# ------------------------------------------------------------

if not df.empty:

    df["quality_status"] = "GOOD"

    temperature_mask = (
        df["measurement"] == "TEMPERATURE"
    )

    pressure_mask = (
        df["measurement"] == "PRESSURE"
    )

    df.loc[
        temperature_mask
        & ~df["value"].between(
            TEMPERATURE_MIN,
            TEMPERATURE_MAX
        ),
        "quality_status"
    ] = "OUT_OF_RANGE"

    df.loc[
        pressure_mask
        & ~df["value"].between(
            PRESSURE_MIN,
            PRESSURE_MAX
        ),
        "quality_status"
    ] = "OUT_OF_RANGE"

    out_of_range_count = int(
        (df["quality_status"] == "OUT_OF_RANGE").sum()
    )

else:
    df["quality_status"] = pd.Series(dtype="object")
    out_of_range_count = 0


# ------------------------------------------------------------
# 11B. FLATLINE DETECTION
# ------------------------------------------------------------

flatline_sensors = []

for sensor_name in EXPECTED_SENSORS:

    sensor_data = (
        df[df["sensor"] == sensor_name]
        if not df.empty
        else pd.DataFrame()
    )

    recent_values = (
        sensor_data
        .sort_values("timestamp")["value"]
        .tail(5)
    )

    # Flatline means the last five readings are identical.
    if (
        len(recent_values) == 5
        and recent_values.nunique() == 1
    ):
        flatline_sensors.append(sensor_name)


flatline_count = len(flatline_sensors)


# ------------------------------------------------------------
# 11C. INCOMPLETE MACHINE DETECTION
# ------------------------------------------------------------

incomplete_machines = []

for machine_id in EXPECTED_MACHINES:

    temperature_id = f"{machine_id}_TEMPERATURE"
    pressure_id = f"{machine_id}_PRESSURE"

    temperature_points = storage.get(
        temperature_id,
        []
    )

    pressure_points = storage.get(
        pressure_id,
        []
    )

    # Check whether either time series is missing or empty.
    if not temperature_points or not pressure_points:

        incomplete_machines.append(machine_id)
        continue

    temperature_times = {
        point.get("timestamp")
        for point in temperature_points
        if point.get("timestamp") is not None
    }

    pressure_times = {
        point.get("timestamp")
        for point in pressure_points
        if point.get("timestamp") is not None
    }

    # Check whether temperature and pressure have
    # matching timestamp sets.
    if temperature_times != pressure_times:

        incomplete_machines.append(machine_id)


incomplete_count = len(incomplete_machines)


# ============================================================
# 12. SENSOR DATA QUALITY SUMMARY
# ============================================================

st.divider()
st.subheader("Sensor Data Quality")

q1, q2, q3 = st.columns(3)

q1.metric(
    "Out-of-Range Readings",
    out_of_range_count
)

q2.metric(
    "Flatline Sensors",
    flatline_count
)

q3.metric(
    "Incomplete Machines",
    incomplete_count
)


# ------------------------------------------------------------
# 12A. QUALITY WARNINGS
# ------------------------------------------------------------

if flatline_sensors:

    st.warning(
        "Flatline detected: "
        + ", ".join(flatline_sensors)
    )


if incomplete_machines:

    st.warning(
        "Incomplete sensor data: "
        + ", ".join(incomplete_machines)
    )


if out_of_range_count > 0:

    st.warning(
        f"{out_of_range_count} readings are outside "
        "the configured limits."
    )


if (
    out_of_range_count == 0
    and flatline_count == 0
    and incomplete_count == 0
):

    st.success(
        "No data-quality issues detected by these checks."
    )


# ------------------------------------------------------------
# 12B. SHOW INVALID READINGS
# ------------------------------------------------------------

if out_of_range_count > 0:

    st.subheader("Out-of-Range Reading Details")

    invalid_readings = df[
        df["quality_status"] == "OUT_OF_RANGE"
    ][
        ["sensor", "timestamp", "value", "quality_status"]
    ]

    st.dataframe(
        invalid_readings,
        width="stretch",
        hide_index=True
    )


# ============================================================
# 13. AUTOMATED ALERT CLASSIFICATION
# ============================================================

st.divider()
st.subheader("Automated Alert Center")

alerts = []

# CRITICAL ALERTS

if pending_dlq > 0:
    alerts.append({
        "Severity": "CRITICAL",
        "Component": "Dead Letter Queue",
        "Message": f"{pending_dlq} records are waiting for recovery."
    })

if failure_rate >= 50:
    alerts.append({
        "Severity": "CRITICAL",
        "Component": "Pipeline",
        "Message": f"Pipeline failure rate is {failure_rate}%."
    })

if out_of_range_count > 0:
    alerts.append({
        "Severity": "CRITICAL",
        "Component": "Data Quality",
        "Message": f"{out_of_range_count} out-of-range readings detected."
    })

# WARNING ALERTS

if failed_runs > 0 and failure_rate < 50:
    alerts.append({
        "Severity": "WARNING",
        "Component": "Pipeline",
        "Message": f"{failed_runs} failed pipeline executions detected."
    })

if stale_tags > 0:
    alerts.append({
        "Severity": "WARNING",
        "Component": "Sensor Freshness",
        "Message": f"{stale_tags} sensors have stale readings."
    })

if flatline_count > 0:
    alerts.append({
        "Severity": "WARNING",
        "Component": "Sensor Monitoring",
        "Message": f"{flatline_count} sensors have flatline readings."
    })

if incomplete_count > 0:
    alerts.append({
        "Severity": "WARNING",
        "Component": "Data Completeness",
        "Message": f"{incomplete_count} machines have incomplete data."
    })

# INFO ALERT

if not alerts:
    alerts.append({
        "Severity": "INFO",
        "Component": "Overall Pipeline",
        "Message": "No monitoring issues detected."
    })

# DISPLAY ALERT SUMMARY

critical_count = sum(
    1 for alert in alerts
    if alert["Severity"] == "CRITICAL"
)

warning_count = sum(
    1 for alert in alerts
    if alert["Severity"] == "WARNING"
)

info_count = sum(
    1 for alert in alerts
    if alert["Severity"] == "INFO"
)

a1, a2, a3 = st.columns(3)

a1.metric("Critical Alerts", critical_count)
a2.metric("Warning Alerts", warning_count)
a3.metric("Info Alerts", info_count)

# DISPLAY ALERT DETAILS

alert_df = pd.DataFrame(alerts)

st.dataframe(
    alert_df,
    width="stretch",
    hide_index=True
)

if critical_count > 0:
    st.error("Critical pipeline issues require attention.")

elif warning_count > 0:
    st.warning("Some monitoring warnings require investigation.")

else:
    st.success("All monitoring checks are healthy.")
# ============================================================
# 13. DEAD LETTER QUEUE DETAILS
# ============================================================

st.divider()
st.subheader("Dead Letter Queue")

if dlq_records:

    dlq_df = pd.DataFrame(dlq_records)

    st.dataframe(
        dlq_df,
        width="stretch",
        hide_index=True
    )

else:
    st.info("No DLQ records available.")


# ============================================================
# 14. PIPELINE EXECUTION HISTORY
# ============================================================

st.divider()
st.subheader("Pipeline Execution History")

if pipeline_runs:

    history_df = pd.DataFrame(pipeline_runs)

    st.dataframe(
        history_df,
        width="stretch",
        hide_index=True
    )

else:
    st.info("No execution history available.")


# ============================================================
# 15. FOOTER
# ============================================================

st.divider()

st.caption(
    "Industrial DataOps Monitoring | "
    "Python + Streamlit + Plotly | "
    "Local Cognite-inspired mock ingestion project"
)
