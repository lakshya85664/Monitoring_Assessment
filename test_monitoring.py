
import unittest

from main import (
    Message,
    WorkerAgent,
    MonitorAgent,
    CoordinatorAgent,
)


class TestMonitoringSystem(unittest.TestCase):

    def setUp(self):
        self.worker = WorkerAgent("worker")
        self.monitor = MonitorAgent()
        self.coordinator = CoordinatorAgent(
            self.worker,
            self.monitor
        )

    def test_normal_task_completion(self):
        self.coordinator.delegate("TEST-01", "normal")

        self.assertEqual(
            self.monitor.task_state["TEST-01"],
            "completed"
        )
        self.assertEqual(len(self.monitor.alerts), 0)

    def test_worker_failure_detection(self):
        self.coordinator.delegate("TEST-02", "failure")

        self.assertEqual(
            self.monitor.task_state["TEST-02"],
            "failed"
        )
        self.assertEqual(
            self.monitor.alerts[-1].status,
            "failed"
        )
        self.assertEqual(
            self.coordinator.recovery_actions[-1]["action"],
            "retry"
        )

    def test_timeout_detection(self):
        self.coordinator.delegate("TEST-03", "timeout")

        self.assertEqual(
            self.monitor.task_state["TEST-03"],
            "completed"
        )
        self.assertEqual(
            self.coordinator.recovery_actions[-1]["action"],
            "reassign"
        )

    def test_conflict_detection(self):
        self.coordinator.delegate("TEST-04", "conflict")

        self.assertEqual(
            self.monitor.task_state["TEST-04"],
            "conflict"
        )
        self.assertEqual(
            self.monitor.alerts[-1].status,
            "conflict"
        )
        self.assertEqual(
            self.coordinator.recovery_actions[-1]["action"],
            "review"
        )

    def test_heartbeat_received(self):
        self.monitor.receive_heartbeat(
            "TEST-05",
            "worker"
        )

        self.assertEqual(
            self.monitor.task_state["TEST-05"],
            "running"
        )
        self.assertEqual(
            self.monitor.events[-1].event,
            "heartbeat"
        )
        self.assertEqual(
            self.monitor.events[-1].status,
            "alive"
        )

    def test_missing_heartbeat_generates_alert(self):
        self.monitor.receive_heartbeat(
            "TEST-06",
            "worker"
        )

        alert = self.monitor.check_heartbeat("TEST-06")

        self.assertEqual(alert.status, "timeout")
        self.assertEqual(
            self.monitor.task_state["TEST-06"],
            "timeout"
        )
        self.assertEqual(len(self.monitor.alerts), 1)

    def test_completed_task_rejects_heartbeat_timeout_check(self):
        self.monitor.observe(
            Message(
                sender="worker",
                recipient="monitor",
                event="completed",
                task_id="TEST-07",
                status="completed",
                detail="done",
            )
        )

        with self.assertRaises(ValueError):
            self.monitor.check_heartbeat("TEST-07")

    def test_backup_worker_reassignment(self):
        primary = WorkerAgent("primary-worker")
        backup = WorkerAgent("backup-worker")
        monitor = MonitorAgent()

        coordinator = CoordinatorAgent(
            primary,
            monitor,
            backup
        )

        coordinator.delegate("TEST-08", "timeout")

        self.assertEqual(
            monitor.task_state["TEST-08"],
            "completed"
        )

        self.assertEqual(
            coordinator.recovery_actions[-1]["action"],
            "reassign"
        )

        self.assertEqual(
            coordinator.recovery_actions[-1]["worker"],
            "backup-worker"
        )

    def test_workflow_trace_records_reassignment(self):
        primary = WorkerAgent("primary-worker")
        backup = WorkerAgent("backup-worker")
        monitor = MonitorAgent()

        coordinator = CoordinatorAgent(
            primary,
            monitor,
            backup
        )

        coordinator.delegate("TEST-09", "timeout")

        event_names = [
            event["event"]
            for event in coordinator.workflow_trace
        ]

        self.assertIn("reassignment", event_names)
        self.assertIn("completed", event_names)


if __name__ == "__main__":
    unittest.main()
