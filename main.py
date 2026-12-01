
from dataclasses import dataclass
from typing import List


# ============================================================
# 1. MESSAGE STRUCTURE
# ============================================================

@dataclass
class Message:
    sender: str
    recipient: str
    event: str
    task_id: str
    status: str
    detail: str = ""


# ============================================================
# 2. WORKER AGENT
# ============================================================

class WorkerAgent:
    def __init__(self, name: str = "worker"):
        self.name = name

    def execute(self, task_id: str, mode: str = "normal") -> List[Message]:
        messages = [
            Message(
                self.name,
                "monitor",
                "progress",
                task_id,
                "running",
                "started",
            )
        ]

        if mode == "normal":
            messages.extend([
                Message(
                    self.name, "monitor", "progress",
                    task_id, "running", "50%"
                ),
                Message(
                    self.name, "monitor", "completed",
                    task_id, "completed", "done"
                ),
            ])

        elif mode == "failure":
            messages.append(
                Message(
                    self.name, "monitor", "failed",
                    task_id, "failed", "worker error"
                )
            )

        elif mode == "timeout":
            messages.append(
                Message(
                    self.name, "monitor", "timeout",
                    task_id, "timeout", "no heartbeat"
                )
            )

        elif mode == "conflict":
            messages.extend([
                Message(
                    self.name, "monitor", "completed",
                    task_id, "completed", "done"
                ),
                Message(
                    self.name, "monitor", "timeout",
                    task_id, "timeout", "late timeout signal"
                ),
            ])

        else:
            raise ValueError(f"Unknown mode: {mode}")

        return messages


# ============================================================
# 3. MONITOR AGENT
# ============================================================

class MonitorAgent:
    def __init__(self):
        self.name = "monitor"
        self.events = []
        self.alerts = []
        self.task_state = {}

    def observe(self, message: Message) -> None:
        """Observe worker messages and update task status."""

        self.events.append(message)
        previous = self.task_state.get(message.task_id)

        if message.event == "completed":
            self.task_state[message.task_id] = "completed"

        elif message.event in {"failed", "timeout"}:

            # Detect contradictory signals.
            if previous == "completed":
                self.task_state[message.task_id] = "conflict"

                alert = Message(
                    sender=self.name,
                    recipient="coordinator",
                    event="alert",
                    task_id=message.task_id,
                    status="conflict",
                    detail=f"contradictory signal: {message.event}",
                )

                self.alerts.append(alert)

            else:
                self.task_state[message.task_id] = message.status

                alert = Message(
                    sender=self.name,
                    recipient="coordinator",
                    event="alert",
                    task_id=message.task_id,
                    status=message.status,
                    detail=message.detail,
                )

                self.alerts.append(alert)

        elif message.event == "progress":
            if previous not in {
                "completed", "failed", "timeout", "conflict"
            }:
                self.task_state[message.task_id] = "running"

        else:
            self.task_state.setdefault(message.task_id, "unknown")

    def receive_heartbeat(
        self, task_id: str, worker_name: str
    ) -> None:
        """Record a worker heartbeat."""

        heartbeat = Message(
            sender=worker_name,
            recipient=self.name,
            event="heartbeat",
            task_id=task_id,
            status="alive",
            detail="worker heartbeat received",
        )

        self.events.append(heartbeat)

        if self.task_state.get(task_id) not in {
            "completed", "failed", "timeout", "conflict"
        }:
            self.task_state[task_id] = "running"

    def check_heartbeat(self, task_id: str) -> Message:
        """Simulate detection of a missing worker heartbeat."""

        if self.task_state.get(task_id) in {
            "completed", "failed", "timeout", "conflict"
        }:
            raise ValueError(
                f"Task {task_id} is not in an active state"
            )

        alert = Message(
            sender=self.name,
            recipient="coordinator",
            event="alert",
            task_id=task_id,
            status="timeout",
            detail="heartbeat missing",
        )

        self.events.append(alert)
        self.alerts.append(alert)
        self.task_state[task_id] = "timeout"

        return alert


# ============================================================
# 4. COORDINATOR AGENT
# ============================================================

class CoordinatorAgent:
    def __init__(
            self,
            worker: WorkerAgent,
            monitor: MonitorAgent,
            backup_worker: WorkerAgent = None
        ):
            self.name = "coordinator"
            self.worker = worker
            self.monitor = monitor
            self.backup_worker = backup_worker or WorkerAgent("backup-worker")
            self.recovery_actions = []
            self.workflow_trace = []

    def delegate(self, task_id: str, mode: str = "normal") -> None:
        """Delegate a task and monitor its execution."""

        print(f"\n[coordinator] delegate {task_id} -> {self.worker.name}")

        self.workflow_trace.append({
            "event": "delegation",
            "task_id": task_id,
            "detail": "coordinator delegated task to worker",
        })

        messages = self.worker.execute(task_id, mode)

        for message in messages:
            print(
                f"[{message.sender} -> {message.recipient}] "
                f"{message.event}: {message.status} "
                f"({message.detail})"
            )

            self.monitor.observe(message)

            self.workflow_trace.append({
                "event": message.event,
                "task_id": message.task_id,
                "status": message.status,
                "detail": message.detail,
            })

        # Handle alerts belonging to this task.
        for alert in self.monitor.alerts:
            if (
                alert.task_id == task_id
                and not any(
                    item["task_id"] == task_id
                    for item in self.recovery_actions
                )
            ):
                self.handle_alert(alert)

    def handle_alert(self, alert: Message) -> None:
        """Choose a recovery action based on the alert."""

        print(
            f"[monitor -> coordinator] ALERT "
            f"{alert.task_id}: {alert.status} - {alert.detail}"
        )

        if alert.status == "conflict":
            action = "review"

            recovery = {
                "task_id": alert.task_id,
                "action": action,
                "reason": alert.detail,
                "alert_status": alert.status,
            }

            self.recovery_actions.append(recovery)

            self.workflow_trace.append({
                "event": "recovery",
                "task_id": alert.task_id,
                "action": action,
                "reason": alert.detail,
            })

            print("[coordinator] recovery action: review")

        elif alert.status == "timeout":
            print("[coordinator] recovery action: reassign")
            self.reassign_task(alert.task_id)

        else:
            action = "retry"

            recovery = {
                "task_id": alert.task_id,
                "action": action,
                "reason": alert.detail,
                "alert_status": alert.status,
            }

            self.recovery_actions.append(recovery)

            self.workflow_trace.append({
                "event": "recovery",
                "task_id": alert.task_id,
                "action": action,
                "reason": alert.detail,
            })

            print("[coordinator] recovery action: retry")

    def reassign_task(self, task_id: str) -> None:
        """Reassign a timed-out task to the backup worker."""

        print(
            f"\n[coordinator] Reassigning {task_id} "
            f"to {self.backup_worker.name}"
        )

        self.workflow_trace.append({
            "event": "reassignment",
            "task_id": task_id,
            "worker": self.backup_worker.name,
            "detail": "task reassigned after timeout",
        })

        messages = self.backup_worker.execute(task_id, "normal")

        for message in messages:
            print(
                f"[{message.sender} -> {message.recipient}] "
                f"{message.event}: {message.status} "
                f"({message.detail})"
            )

            self.monitor.observe(message)

            self.workflow_trace.append({
                "event": message.event,
                "task_id": message.task_id,
                "status": message.status,
                "detail": message.detail,
                "worker": self.backup_worker.name,
            })

        self.recovery_actions.append({
            "task_id": task_id,
            "action": "reassign",
            "worker": self.backup_worker.name,
            "reason": "original worker timed out",
            "alert_status": "timeout",
        })


# ============================================================
# 5. MANUAL DEMONSTRATION
# ============================================================

if __name__ == "__main__":

    print("=" * 60)
    print("MONITORING ASSESSMENT")
    print("=" * 60)

    modes = ["normal", "failure", "timeout", "conflict"]

    for mode in modes:
        print(f"\n{'=' * 20} {mode.upper()} {'=' * 20}")

        worker = WorkerAgent()
        monitor = MonitorAgent()
        coordinator = CoordinatorAgent(worker, monitor)

        task_id = f"TASK-{mode.upper()}"

        coordinator.delegate(task_id, mode)

        print("\nTask state:", monitor.task_state)
        print("Recovery actions:", coordinator.recovery_actions)
        print("Total events:", len(monitor.events))

    print("\n" + "=" * 60)
    print("HEARTBEAT MONITORING DEMONSTRATION")
    print("=" * 60)

    monitor = MonitorAgent()

    monitor.receive_heartbeat("HB-01", "worker")

    print("After heartbeat:", monitor.task_state)
    print("Heartbeat event:", monitor.events[-1])

    alert = monitor.check_heartbeat("HB-01")

    print("After missing heartbeat:", monitor.task_state)
    print("Generated alert:", alert)
    print("Alert count:", len(monitor.alerts))
