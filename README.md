
# Monitoring Assessment – Multi-Agent Systems

## 1. Project Overview

This project implements a monitoring system for a multi-agent architecture using Python.

The system contains three main agent roles:

- **Coordinator Agent:** Delegates tasks, receives monitoring alerts, and selects recovery actions.
- **Worker Agent:** Executes assigned tasks and reports progress, completion, failure, or timeout events.
- **Monitor Agent:** Observes agent messages, maintains task states, records events, and generates alerts.

The implementation demonstrates how monitoring can improve visibility, reliability, and recovery in multi-agent workflows.

## 2. Objectives

- Implement structured communication between agents.
- Track task progress and execution status.
- Detect worker failures and timeouts.
- Identify contradictory task signals.
- Generate actionable monitoring alerts.
- Implement heartbeat monitoring.
- Reassign timed-out tasks to a backup worker.
- Maintain an inspectable workflow event trail.

## 3. Technologies Used

- Python 3.10+
- Dataclasses
- Type hints
- Python unittest framework
- Pytest
- JSON
- Python pathlib

The project uses Python's standard library and does not require external runtime dependencies.

## 4. Project Structure

```text
Monitoring_Assessment/
│
├── main.py
├── test_monitoring.py
├── generate_evidence.py
├── README.md
├── requirements.txt
├── .gitignore
│
├── outputs/
│   └── evidence_summary.json
│
├── reports/
│
└── tests/
```

## 5. System Architecture

### Worker Agent

The Worker Agent executes tasks and produces structured messages.

Supported execution modes:

- `normal`: Reports progress and successful completion.
- `failure`: Reports a worker failure.
- `timeout`: Reports a timeout.
- `conflict`: Reports completion followed by a contradictory timeout signal.

### Monitor Agent

The Monitor Agent:

- Stores observed events.
- Maintains task execution states.
- Detects failures and timeouts.
- Identifies contradictory signals.
- Generates alerts for the Coordinator Agent.
- Records worker heartbeat messages.
- Simulates missing-heartbeat detection.

### Coordinator Agent

The Coordinator Agent:

- Delegates tasks to workers.
- Processes monitoring alerts.
- Records recovery actions.
- Requests review for conflicting signals.
- Retries failed tasks.
- Reassigns timed-out tasks to a backup worker.

## 6. Monitoring and Recovery Scenarios

| Scenario | Detection | Recovery |
|---|---|---|
| Normal | Task completed | No recovery needed |
| Failure | Worker failure alert | Retry action recorded |
| Timeout | Timeout alert | Backup worker reassignment |
| Conflict | Contradictory signals | Manual review action |
| Missing heartbeat | Heartbeat timeout alert | Alert generated |

The timeout recovery demonstration assigns the task to a backup worker and verifies successful completion.

## 7. Installation and Execution

### Prerequisites

- Python 3.10 or newer
- Windows, Linux, or macOS

### Step 1: Navigate to the project directory

```cmd
cd /d E:\Tayana_Projects\Multi_Agent_Systems\Monitoring_Assessment
```

### Step 2: Run the monitoring demonstration

```cmd
python main.py
```

### Step 3: Run automated tests

```cmd
python -m pytest -q
```

Alternatively:

```cmd
python -m unittest -v test_monitoring
```

### Step 4: Generate evidence

```cmd
python generate_evidence.py
```

The generated evidence is saved to:

```text
outputs/evidence_summary.json
```

## 8. Test Results

The project includes nine automated tests covering:

1. Normal task completion.
2. Worker failure detection.
3. Timeout detection and reassignment.
4. Conflict detection.
5. Heartbeat reception.
6. Missing-heartbeat alert generation.
7. Heartbeat timeout protection for completed tasks.
8. Backup worker reassignment.
9. Workflow trace verification.

**Verified result: 9 tests passed.**

## 9. Evidence and Observability

The evidence generator creates a JSON summary containing:

- Scenario names and task identifiers.
- Final task states.
- Monitoring alerts.
- Recovery actions.
- Workflow event traces.
- Heartbeat monitoring results.

This makes the monitoring behavior inspectable after execution.

## 10. Limitations

- Heartbeat monitoring is simulated rather than implemented with a real-time scheduler.
- Worker execution is sequential rather than concurrent.
- Timeout events are simulated through predefined execution modes.
- Recovery actions are demonstrated locally without distributed infrastructure.
- Backup-worker reassignment does not include persistent queues or network communication.

## 11. Reflection

This project helped me understand the importance of monitoring in multi-agent systems. I learned that delegating tasks to agents is not enough; a reliable system must also observe their execution, track progress, detect failures, and respond appropriately when unexpected events occur.

I implemented three main components: a Coordinator Agent, Worker Agent, and Monitor Agent. The Worker Agent generates structured messages to report progress, completion, failure, and timeout events. The Monitor Agent observes these messages, maintains task states, stores event history, and generates alerts. The Coordinator Agent uses these alerts to decide the appropriate recovery action.

One important learning outcome was handling contradictory signals. A task may report completion and subsequently produce a timeout signal. Instead of silently accepting the latest message, the monitoring system identifies the conflict and requests review. I also implemented heartbeat monitoring to demonstrate how a missing worker signal can be detected.

The worker reassignment exercise was particularly useful. When the primary worker times out, the Coordinator Agent assigns the task to a backup worker. The backup worker executes the task, and the Monitor Agent records its successful completion.

Finally, I created automated tests and a JSON evidence generator to verify the system's behavior. This project improved my understanding of agent coordination, event tracking, fault detection, recovery strategies, and testing reliable multi-agent workflows.
