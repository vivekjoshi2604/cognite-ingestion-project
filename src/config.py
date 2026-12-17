
import json
import os
from pathlib import Path

# ============================================================
# DATAOPS ENVIRONMENT CONFIGURATION LOADER
# ============================================================

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Read environment variable; default to DEV
ENVIRONMENT = os.getenv("DATAOPS_ENV", "DEV").upper()

# Supported environments
SUPPORTED_ENVIRONMENTS = ["DEV", "TEST", "PROD"]

if ENVIRONMENT not in SUPPORTED_ENVIRONMENTS:
    raise ValueError(
        f"Invalid environment: {ENVIRONMENT}. "
        f"Choose DEV, TEST, or PROD."
    )

# Build configuration file path
CONFIG_FILE = BASE_DIR / "config" / f"{ENVIRONMENT.lower()}.json"

# Load JSON configuration
with open(CONFIG_FILE, "r", encoding="utf-8") as file:
    CONFIG = json.load(file)

# ============================================================
# MAP JSON VALUES TO EXISTING PYTHON CONSTANTS
# ============================================================

STALE_THRESHOLD_MINUTES = CONFIG["freshness"]["stale_threshold_minutes"]
CRITICAL_THRESHOLD_MINUTES = CONFIG["freshness"]["critical_threshold_minutes"]

TEMPERATURE_MIN = CONFIG["validation"]["temperature_min"]
TEMPERATURE_MAX = CONFIG["validation"]["temperature_max"]
PRESSURE_MIN = CONFIG["validation"]["pressure_min"]
PRESSURE_MAX = CONFIG["validation"]["pressure_max"]

CRITICAL_FAILURE_RATE = CONFIG["alerts"]["critical_failure_rate"]
WARNING_FAILURE_RATE = CONFIG["alerts"]["warning_failure_rate"]
MAX_PENDING_DLQ = CONFIG["alerts"]["max_pending_dlq"]

HEALTHY_SCORE = CONFIG["machine_health"]["healthy_score"]
WARNING_SCORE = CONFIG["machine_health"]["warning_score"]

CRITICAL_SENSOR_PENALTY = CONFIG["machine_health"]["critical_sensor_penalty"]
STALE_SENSOR_PENALTY = CONFIG["machine_health"]["stale_sensor_penalty"]
MISSING_SENSOR_PENALTY = CONFIG["machine_health"]["missing_sensor_penalty"]
FLATLINE_SENSOR_PENALTY = CONFIG["machine_health"]["flatline_sensor_penalty"]
INGESTION_FAILURE_PENALTY = CONFIG["machine_health"]["ingestion_failure_penalty"]
INCOMPLETE_MACHINE_PENALTY = CONFIG["machine_health"]["incomplete_machine_penalty"]

MIN_SLOW_EXECUTION_SECONDS = CONFIG["performance"]["min_slow_execution_seconds"]
SLOW_EXECUTION_MULTIPLIER = CONFIG["performance"]["slow_execution_multiplier"]

# ============================================================
# CONFIGURATION STATUS
# ============================================================

print(f"DataOps {ENVIRONMENT} configuration loaded successfully.")
print(f"Configuration file: {CONFIG_FILE}")
