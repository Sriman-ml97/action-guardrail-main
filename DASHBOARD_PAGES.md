# Action Guardrails Dashboard Interface Guide

This document captures the visual layout and page designs of the **Action Guardrails** user interface.

---

## Page Gallery

Here are the first 7 system views. (The remaining pages will be added as they are uploaded).

### 1. Dashboard (Analytics)
Shows statistics for total actions evaluated, actions allowed, blocked actions, pending HITL reviews, and logged bypasses. Includes real-time graphs for tool usage and recent activities logs.

![Dashboard](docs/images/dashboard.png)

---

### 2. Login Page
The secure entrance screen for accessing the guardrails workspace, implementing role-based authentication credentials.

![Login Page](docs/images/login.png)

---

### 3. Audit Logs
Detailed query history page representing all system actions, parameters, matched policies, decision results, and execution statuses.

![Audit Logs](docs/images/audit_logs.png)

---

### 4. HITL Queue
The reviewer/operator's approval panel containing pending requests, raw JSON parameters, reasons for suspension, and direct Approve/Reject controls.

![HITL Queue](docs/images/hitl_queue.png)

---

### 5. Policies Registry
Administrative interface showing all active rules, criteria specifications (like limits or substrings), outcomes, and configuration reloading features.

![Policies](docs/images/policies.png)

---

### 6. Action Simulator
Interactive terminal allowing users to compose test actions and parameters (e.g. database deletes) to verify the system's execution result in real time.

![Action Simulator](docs/images/action_simulator.png)

---

### 7. Policy Dry Run
Pre-flight evaluation tool enabling developers to submit prompt/action parameters and trace exactly which guardrail policies would trigger, without actual execution.

![Policy Dry Run](docs/images/policy_dry_run.png)

