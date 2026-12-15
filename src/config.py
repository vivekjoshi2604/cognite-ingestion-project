
# ============================================================
# DATAOPS PIPELINE CONFIGURATION
# ============================================================

# ------------------------------------------------------------
# SENSOR DATA FRESHNESS THRESHOLDS
# ------------------------------------------------------------

STALE_THRESHOLD_MINUTES = 60

CRITICAL_THRESHOLD_MINUTES = 120


# ------------------------------------------------------------
# SENSOR DATA VALIDATION THRESHOLDS
# ------------------------------------------------------------

TEMPERATURE_MIN = -50
TEMPERATURE_MAX = 150

PRESSURE_MIN = 0
PRESSURE_MAX = 100


# ------------------------------------------------------------
# PIPELINE ALERT THRESHOLDS
# ------------------------------------------------------------

CRITICAL_FAILURE_RATE = 50

WARNING_FAILURE_RATE = 0

MAX_PENDING_DLQ = 5


# ------------------------------------------------------------
# MACHINE HEALTH SCORING
# ------------------------------------------------------------

HEALTHY_SCORE = 80

WARNING_SCORE = 50

CRITICAL_SENSOR_PENALTY = 40

STALE_SENSOR_PENALTY = 20

MISSING_SENSOR_PENALTY = 50

FLATLINE_SENSOR_PENALTY = 20

INGESTION_FAILURE_PENALTY = 20

INCOMPLETE_MACHINE_PENALTY = 30


# ------------------------------------------------------------
# PIPELINE PERFORMANCE
# ------------------------------------------------------------

MIN_SLOW_EXECUTION_SECONDS = 5

SLOW_EXECUTION_MULTIPLIER = 2


print("DataOps configuration loaded successfully.")
