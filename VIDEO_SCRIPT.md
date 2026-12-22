# Action Guardrails — Video Presentation Script

This script is written in a natural, conversational human tone, complete with visual cues (`[Visual Cue]`) to guide your screen actions while recording.

---

## Act 1: Introduction and Core Concepts (0:00 - 1:15)

`[Visual Cue: Start on the React Dashboard showing the clean layout, metrics cards, and recent activities]`

**Speak:**
> "Hey everyone! Today, I want to walk you through a project I've been working on called **Action Guardrails**. 
> 
> If you've worked with AI agents or automated scripts, you know the biggest risk: how do you stop an autonomous agent from doing something catastrophic, like deleting a database, sending unauthorized emails to external clients, or reading confidential files?
> 
> Traditional firewalls or post-execution logs aren't enough. We need **pre-execution gating**. And that is exactly what Action Guardrails does. 
> 
> The core safety invariant here is simple: **no tool parameter ever touches execution without passing policy check first.**"

`[Visual Cue: Hover over the decision chart or click on the 'Policies' sidebar item]`

**Speak:**
> "Every intercepted action is evaluated against our ruleset and resolved into one of four possible decisions:
> * **Allow**: Safe actions run immediately.
> * **Log and Allow**: Allowed to run, but explicitly flagged as monitored for auditing.
> * **Block**: Instantly halted, returning a 403 error before it reaches the dispatcher.
> * **Require HITL (Human-in-the-Loop)**: Suspended, and pushed to an operator's queue for manual review.
> 
> Let's look at how this is structured in the code."

---

## Act 2: Codebase Architecture (1:15 - 2:45)

`[Visual Cue: Open your code editor, showing the folder structure of action-guardrails]`

**Speak:**
> "The project is structured logically, splitting the backend services from our React frontend panel.
> 
> Let's start with where the policy decisions are made: `evaluator/evaluator.py`.
> Here we have our in-memory rules evaluator. It processes policies sequentially. If a tool call comes in—say, `database.delete`—it checks if the records parameter exceeds our threshold limit. If it's `email.send`, it verifies the recipient domain against our internal domain settings or checks if the message text contains wildcards.
> 
> The coordinator of this flow is `app/services/guardrail_service.py`."

`[Visual Cue: Switch file view to guardrail_service.py]`

**Speak:**
> "This service handles loading our configurations from YAML and DB. To keep things fast and prevent database overhead, it implements an LRU Cache. If the agent repeats the exact same tool calls, the cache resolves the outcome in microseconds.
> 
> Finally, here is `tools/dispatcher.py`—the dispatcher is the security boundary. Unless the guardrail service explicitly returns an 'allow' outcome, the request parameters are never forwarded to our database, filesystem, or email helper modules."

---

## Act 3: How the Project Was Built (Git Commit History) (2:45 - 4:15)

`[Visual Cue: Open the GitHub/GitLab commit history screen showing the list of phase-by-phase commits]`

**Speak:**
> "I built this project incrementally, and looking at the git history tells a clear story of how it came together.
> 
> I started with **Phase 1 to 4** by setting up the project structure, defining the data models for actions, policies, and outcomes, and building the core policy evaluator and YAML loader.
> 
> In **Phase 5 to 7**, I focused on the execution pipeline. I implemented our database audit logging schema to track latency, and built the central `ToolDispatcher` together with safe mock tool scripts for database, email, and filesystems.
> 
> Then, in **Phases 8 to 11**, the focus shifted to verification and safety. I added the Human-in-the-Loop decision table, created a dry run mode to verify policies without triggering side-effects, and wrote comprehensive unit tests using pytest.
> 
> Just yesterday, I migrated the python engine into a robust, asynchronous **FastAPI** backend with role-based JWT authentication, and built this entire premium dark-themed React Admin dashboard. 
> 
> Finally, today I polished the tools configurations and added our system architecture overview."

---

## Act 4: Live Demo (4:15 - 5:30)

`[Visual Cue: Click on the 'Action Simulator' sidebar page]`

**Speak:**
> "Let's see the system in action.
> 
> Suppose our agent attempts to call `database.delete` with a count parameter of 200. According to our `policies.yaml` configuration, the threshold limit is 100 records. Let's hit Execute."

`[Visual Cue: Enter database.delete and count: 200 in the simulator, click Execute, show the resulting 403 Blocked dialog]`

**Speak:**
> "As you can see, the policy engine matches our `delete_limit` rule, blocks execution, and returns a 403 Forbidden. Nothing is deleted.
> 
> Now, what if the agent wants to send a notification email to an external client?"

`[Visual Cue: Navigate to email.send, enter an external recipient email, click Execute, show the 202 Pending status]`

**Speak:**
> "This time, the engine resolves to `require_hitl`. It suspends execution and returns a 202 Accepted status. Let's jump over to the HITL Queue tab."

`[Visual Cue: Navigate to the HITL Queue page, showing the pending request]`

**Speak:**
> "As a reviewer, I can inspect the raw email body, see why it was held, and choose to approve it. Let's click Approve."

`[Visual Cue: Click Approve, show the toast notification and the refreshed audit log history]`

**Speak:**
> "The action is dispatched immediately, and the transaction is recorded as executed. 
> 
> We can inspect all of this latency telemetry and rule matching history inside our Audit Logs panel."

---

## Act 5: Conclusion (5:30 - 6:00)

`[Visual Cue: Go back to the main Dashboard screen]`

**Speak:**
> "Action Guardrails provides a reliable pre-execution sandbox environment. It gives developers total control over AI tool parameters before they can cause damage, ensuring robust safety standards.
> 
> Thanks for watching!"
