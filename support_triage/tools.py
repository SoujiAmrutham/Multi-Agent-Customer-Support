import json
import re
from uuid import uuid4

from agents import (
    RunContextWrapper,
    ToolGuardrailFunctionOutput,
    ToolInputGuardrailData,
    ToolOutputGuardrailData,
    function_tool,
    tool_input_guardrail,
    tool_output_guardrail,
)


class SupportContext:
    """Trusted, authenticated application context for a single customer session."""

    def __init__(self, customer_id: str, session_id: str) -> None:
        self.customer_id = customer_id
        self.session_id = session_id


@tool_input_guardrail
def validate_tool_scope(data: ToolInputGuardrailData) -> ToolGuardrailFunctionOutput:
    customer_id = getattr(data.context.context, "customer_id", "")
    try:
        arguments = json.loads(data.context.tool_arguments)
    except json.JSONDecodeError:
        return ToolGuardrailFunctionOutput.reject_content("The tool request was invalid.")

    if not customer_id or not isinstance(arguments, dict):
        return ToolGuardrailFunctionOutput.reject_content(
            "The authenticated customer context is missing or invalid."
        )

    details = arguments.get("details", "")
    title = arguments.get("title", "")
    if not isinstance(details, str) or not isinstance(title, str):
        return ToolGuardrailFunctionOutput.reject_content("Ticket fields must be text.")
    if len(title) > 120 or len(details) > 1200:
        return ToolGuardrailFunctionOutput.reject_content(
            "Ticket title or details exceed the allowed length."
        )
    if re.search(r"\b\d{13,19}\b", f"{title} {details}"):
        return ToolGuardrailFunctionOutput.reject_content(
            "Do not include full payment-card numbers in support tickets."
        )
    return ToolGuardrailFunctionOutput.allow({"scope": "authenticated_customer"})


@tool_output_guardrail
def screen_tool_output(data: ToolOutputGuardrailData) -> ToolGuardrailFunctionOutput:
    output = str(data.output)
    if re.search(r"\b(?:sk-[A-Za-z0-9_-]{12,}|\d{13,19})\b", output):
        return ToolGuardrailFunctionOutput.reject_content(
            "Tool output withheld because it may contain sensitive data."
        )
    return ToolGuardrailFunctionOutput.allow({"screened": True})


@function_tool(tool_input_guardrails=[validate_tool_scope], tool_output_guardrails=[screen_tool_output])
def lookup_billing_record(context: RunContextWrapper[SupportContext]) -> str:
    """Read the authenticated customer's synthetic billing summary."""
    customer_id = context.context.customer_id
    return json.dumps(
        {
            "customer_id": customer_id,
            "plan": "Standard",
            "invoice_status": "Paid",
            "renewal_date": "2026-12-31",
            "data_source": "synthetic_demo",
        }
    )


@function_tool(tool_input_guardrails=[validate_tool_scope], tool_output_guardrails=[screen_tool_output])
def lookup_technical_record(context: RunContextWrapper[SupportContext]) -> str:
    """Read synthetic product diagnostics for the authenticated customer."""
    return json.dumps(
        {
            "customer_id": context.context.customer_id,
            "service_status": "Operational",
            "recent_incidents": 0,
            "data_source": "synthetic_demo",
        }
    )


@function_tool(tool_input_guardrails=[validate_tool_scope], tool_output_guardrails=[screen_tool_output])
def lookup_account_record(context: RunContextWrapper[SupportContext]) -> str:
    """Read the authenticated customer's synthetic account settings summary."""
    return json.dumps(
        {
            "customer_id": context.context.customer_id,
            "account_status": "Active",
            "mfa_enabled": True,
            "data_source": "synthetic_demo",
        }
    )


@function_tool(tool_input_guardrails=[validate_tool_scope], tool_output_guardrails=[screen_tool_output])
def create_technical_ticket(
    context: RunContextWrapper[SupportContext], title: str, details: str
) -> str:
    """Create a simulated support ticket; this does not contact an external service."""
    ticket_id = f"DEMO-{uuid4().hex[:8].upper()}"
    return json.dumps(
        {
            "ticket_id": ticket_id,
            "customer_id": context.context.customer_id,
            "title": title,
            "status": "simulated",
        }
    )
