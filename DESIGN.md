# Design notes

## Goal

Demonstrate intent routing, safe delegation, persisted session memory, layered guardrails, direct Responses API usage, and observable execution in a small app that can run locally.

## Workflow

1. The CLI starts or resumes an SDK `SQLiteSession` and constructs a trusted `SupportContext`.
2. The router's blocking input guardrail checks the initial request before model work begins.
3. The router selects one specialist through an SDK handoff. The handoff and every agent/model/tool span are part of the SDK trace.
4. Specialists may use narrow function tools. Tool input guardrails execute before the function and output guardrails screen the result.
5. A final-output guardrail checks the last agent's response before it is shown.
6. `/summary` reads stored conversation items and calls the Responses API for a recap.

## Safety and data boundaries

The app's records and diagnostic results are fixed synthetic examples. Ticket creation returns a generated demo identifier and performs no external side effect. Production integrations would need authenticated identity, server-side authorization on every tool call, least-privilege service credentials, idempotency, approval gates for consequential actions, and a retention policy.

Sensitive trace payload capture is disabled with `trace_include_sensitive_data=False`. The SDK still records trace structure and event metadata. Session history is stored locally in SQLite and should be treated as sensitive if real customer data is ever used.

Guardrail pattern matching is intentionally transparent for the lab and is not a robust general-purpose prompt-injection or PII detector. Failures from the LLM/API are reported to the terminal rather than converted to successful-looking replies.

## Tradeoffs

- One router and three specialists keep handoff behavior easy to inspect.
- SDK-managed SQLite sessions preserve the full interaction, including handoff history, without hand-written transcript replay.
- The standalone recap route demonstrates direct Responses API use; normal agent turns use the Agents SDK's OpenAI Responses model path.
- Mock tools make the example deterministic and safe to publish; replace them behind the existing narrow tool boundaries for an authorized integration.

## Validation

`python -m pytest` exercises allowed and blocked input, blocked output, and missing trusted tool context without requiring an API call. A live end-to-end handoff and dashboard trace require `OPENAI_API_KEY`.
