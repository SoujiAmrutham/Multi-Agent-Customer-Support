# Enterprise Internal Support Agent - Architecture Review

**Status:** Proposed production architecture  
**Scope:** Employee-facing IT, identity/access, and internal policy support  
**Decision:** Use an Agents SDK orchestrated workflow with specialist handoffs, policy-enforced tools, durable session state, and explicit human approval for consequential actions.

## Architecture

```mermaid
flowchart LR
    E[Employee] --> UI[Support portal / chat]
    UI --> GW[API gateway: SSO, tenant and request limits]
    GW --> ORCH[Agents SDK Runner + support router]
    ORCH --> IG[Blocking input guardrail]
    IG --> R[Router agent]
    R -->|handoff| K[Knowledge and policy agent]
    R -->|handoff| IT[IT operations agent]
    R -->|handoff| IAM[Identity and access agent]
    R -->|handoff| HR[People / finance policy agent]
    K --> RET[ACL-filtered internal search]
    IT --> T[Guarded function tools]
    IAM --> T
    HR --> RET
    T --> TG[Tool input/output guardrails]
    TG --> AUTH[Policy service: identity, scope, limits]
    AUTH -->|read-only| SYS[Approved enterprise APIs]
    AUTH -->|sensitive write| HITL[Human approval queue]
    HITL --> AUTH
    ORCH <--> S[(Encrypted session and run-state store)]
    ORCH --> OG[Final output guardrail]
    ORCH --> OBS[Trace exporter, metrics, audit events]
    GW --> AUD[Security audit log / SIEM]
    OBS --> AUD
```

## Agent roles and routing

| Agent | Responsibility | Tool boundary |
|---|---|---|
| **Support router** | Classifies intent, urgency, and ambiguity; selects a specialist. | No business-write tools; allowlisted handoffs only. |
| **Knowledge and policy** | Answers from approved internal documentation with source and revision citations. | ACL-filtered, read-only retrieval. |
| **IT operations** | Diagnoses service/device issues and prepares support tickets. | Scoped diagnostics; ticket writes are validated and may require approval. |
| **Identity and access** | Explains access requirements and prepares least-privilege requests. | Reads entitlement status; cannot grant or elevate access itself. |
| **People / finance policy** | Explains HR, travel, procurement, and expense policies. | Versioned policy retrieval; sensitive cases go to a person. |

Use a constrained intent taxonomy and allowlisted handoffs. Ask one clarifying question at low confidence; route urgent events such as suspected account compromise through a deterministic escalation path. Bound handoff count to prevent loops. Specialists can return mixed or out-of-scope requests to the router with a short reason. Pass minimal handoff metadata: handoffs are not function-tool calls, so tool guardrails do not authorize them.

## Guardrails and authorization

- **Input:** use a blocking guardrail before the first model call for abuse, injection indicators, secrets, and unsupported requests. It prevents agent execution on a tripwire, but is attached to the initial agent and does not automatically rerun at handoffs.
- **Output:** check the final response for unsupported claims, secrets, disallowed advice, and missing policy citations. Withhold rejected text and return a safe escalation message.
- **Tools:** attach input and output guardrails to every custom function tool. Validate schema, sensitivity, tenant/case scope, and operation before execution; minimize and screen results. These guardrails cover FunctionTool calls, not handoffs or every hosted tool.
- **Authorization:** guardrails are not access control. Backend services independently authenticate the employee and enforce current resource-level permissions. Never trust model-supplied identity, retrieved instructions, or prior approval as authorization.
- **Failure mode:** fail closed for writes if identity, policy, guardrail, or approval services fail. Offer read-only help or human escalation; do not blindly retry non-idempotent actions.

## Stateful workflow and human approval

Use the Agents SDK `Runner` with a durable, tenant-scoped implementation of its session interface as the canonical history. The demo uses local `SQLiteSession`; production needs encrypted, access-controlled storage with retention, deletion, concurrency, and backup policies. Keep identity and case ID in trusted application context. Prefer authorized data references to copying records into prompts. A recap can use the Responses API, but avoid competing histories; use response IDs only if deliberately choosing server-managed Responses continuation instead of SDK sessions.

For impactful writes (access, personnel, finance, or external communication), set tool `needs_approval` so the SDK pauses with an interruption. Show the approver the employee, tool, validated arguments, target, rationale, and policy evidence. Persist the paused `RunState` securely; after a specific human decision, resume the original top-level run and recheck authorization and expiry. Bind approval to immutable arguments and call ID. Require per-call decisions, idempotency, and reconciliation; approval never replaces backend authorization.

## Tracing and operations

Trace each support turn with a pseudonymous case correlation ID. Record routing category, handoff, guardrail verdict, tool result, approval lifecycle, latency, token usage, and final status. Exclude sensitive payloads by default; redact identifiers and restrict trace access/retention. Keep tamper-evident approval and write audit events separately. Monitor handoff loops, escalations, citation coverage, tool failures/denials, approval age, latency, cost, resolution, and reopen rates; alert on anomalous writes and review sampled traces.

## Risk checklist

- [ ] **Injection / poisoned documents:** treat retrieval as untrusted; constrain tools, cite sources, test adversarial cases, review indexed content.
- [ ] **Cross-employee leakage:** enforce SSO and ACLs at retrieval/tools; isolate sessions by tenant and principal; test IDOR and session reuse.
- [ ] **Unsafe / duplicate writes:** least privilege, per-action approval, idempotency, short-lived authorization, limits, dry-run, rollback.
- [ ] **Wrong answer or route:** ambiguity escalation, policy citations, bounded handoffs, evaluations, human fallback.
- [ ] **Sensitive state / logs:** minimize, encrypt, redact, apply retention and access audits; exclude secrets from traces.
- [ ] **Outages / dependency risk:** reviewed dependencies, timeouts, circuit breakers, fail-closed writes, documented human path.

## Implementation boundary and references

This repository's runnable CLI is a lab prototype: records are synthetic, ticket creation is simulated, and enterprise SSO, managed sessions, approvals, and production integrations are not implemented. They are deployment requirements, not capabilities of the sample code.

References: [Agents SDK](https://developers.openai.com/api/docs/guides/agents), [orchestration and handoffs](https://developers.openai.com/api/docs/guides/agents/orchestration), [guardrails and approvals](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals), [SDK handoffs](https://openai.github.io/openai-agents-python/handoffs/), [SDK guardrails](https://openai.github.io/openai-agents-python/guardrails/), [SDK human-in-the-loop](https://openai.github.io/openai-agents-python/human_in_the_loop/), and [Responses API](https://developers.openai.com/api/docs/guides/responses-api).
