
import json
import pandas as pd

with open("data/mock_cognite_storage.json", "r") as file:
    storage = json.load(file)

target_timestamp = int(
    pd.Timestamp("2026-12-01 10:07:00+00:00").timestamp() * 1000
)

for external_id in [
    "PUMP_001_TEMPERATURE",
    "PUMP_001_PRESSURE"
]:
    matching_records = [
        point for point in storage.get(external_id, [])
        if point["timestamp"] == target_timestamp
    ]

    print(f"\n{external_id}")
    print(f"Matching records: {len(matching_records)}")

    for record in matching_records:
        print(record)
