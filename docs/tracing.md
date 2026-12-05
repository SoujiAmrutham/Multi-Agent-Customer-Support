# Tracing evidence

The app wraps each support turn in `trace("Customer Support Triage", group_id=session_id)` and configures the runner to use the same workflow name. The Agents SDK automatically records agent/model generations, guardrails, handoffs, and function-tool calls. `flush_traces()` is called after each turn so buffered events are sent promptly.

Sensitive generation/tool payload capture is disabled in the runner configuration. Tracing must also be enabled for the OpenAI project, and the environment must allow trace export. An API key and network access are required for an actual trace.

## Capture a live dashboard screenshot

1. Set `OPENAI_API_KEY` and run `python -m support_triage`.
2. Send a normal support request such as `Why was I charged this month?` and wait for the answer.
3. Open [OpenAI Traces](https://platform.openai.com/traces), select the latest **Customer Support Triage** trace, and verify the router, handoff, specialist, guardrail, and tool spans.
4. Capture the trace details view and save it as `docs/assets/live-trace.png`. Do not include API keys, customer content, or other sensitive values.

`docs/assets/sample-trace.svg` is an illustrative event-sequence visualization for readers. It is not a screenshot captured from the OpenAI dashboard and should not be represented as one.
