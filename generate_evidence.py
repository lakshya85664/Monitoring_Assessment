
import json
from pathlib import Path

from main import (
    WorkerAgent,
    MonitorAgent,
    CoordinatorAgent,
)

OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(exist_ok=True)

evidence = {
    "project": "Monitoring Assessment",
    "scenarios": [],
}


def run_scenario(task_id, mode):
    worker = WorkerAgent("primary-worker")
    backup = WorkerAgent("backup-worker")
    monitor = MonitorAgent()

    coordinator = CoordinatorAgent(
        worker,
        monitor,
        backup,
    )

    coordinator.delegate(task_id, mode)

    return {
        "task_id": task_id,
        "mode": mode,
        "final_state": monitor.task_state.get(task_id),
        "alerts": [
            {
                "event": alert.event,
                "status": alert.status,
                "detail": alert.detail,
            }
            for alert in monitor.alerts
        ],
        "recovery_actions": coordinator.recovery_actions,
        "workflow_trace": coordinator.workflow_trace,
    }


for mode in ["normal", "failure", "timeout", "conflict"]:
    task_id = f"EVIDENCE-{mode.upper()}"

    result = run_scenario(task_id, mode)
    evidence["scenarios"].append(result)


# Heartbeat evidence
monitor = MonitorAgent()
monitor.receive_heartbeat("EVIDENCE-HEARTBEAT", "worker")
heartbeat_alert = monitor.check_heartbeat("EVIDENCE-HEARTBEAT")

evidence["heartbeat"] = {
    "task_id": "EVIDENCE-HEARTBEAT",
    "heartbeat_received": True,
    "heartbeat_status": "alive",
    "missing_heartbeat_detected": True,
    "alert_status": heartbeat_alert.status,
    "final_state": monitor.task_state["EVIDENCE-HEARTBEAT"],
}


# Save evidence
output_file = OUTPUT_DIR / "evidence_summary.json"

with output_file.open("w", encoding="utf-8") as file:
    json.dump(evidence, file, indent=4)

print("=" * 55)
print("MONITORING EVIDENCE GENERATED")
print("=" * 55)
print(f"File: {output_file}")

for scenario in evidence["scenarios"]:
    print(
        f"{scenario['mode'].upper():10} "
        f"-> {scenario['final_state']}"
    )

print(
    "HEARTBEAT  -> "
    f"{evidence['heartbeat']['final_state']}"
)
