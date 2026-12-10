
import pandas as pd
from datetime import datetime, timedelta
import random
import os

os.makedirs("data", exist_ok=True)

machines = ["PUMP_001", "PUMP_002", "PUMP_003"]

records = []
start_time = datetime.now() - timedelta(hours=1)

for machine in machines:
    for i in range(12):
        timestamp = start_time + timedelta(minutes=i * 5)

        records.append({
            "machine_id": machine,
            "temperature": round(random.uniform(65, 90), 2),
            "pressure": round(random.uniform(18, 30), 2),
            "timestamp": timestamp.isoformat()
        })

df = pd.DataFrame(records)

df.to_csv("data/machine_readings.csv", index=False)

print("Industrial sample data generated!")
print(df.head())
