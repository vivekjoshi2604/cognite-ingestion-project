
from execution_tracker import start_execution, finish_execution

execution = start_execution()

print("Execution started:")
print(execution)

execution["total_records"] = 40
execution["successful_machines"] = 3
execution["failed_machines"] = 0
execution["datapoints_inserted"] = 6

finish_execution(execution)
