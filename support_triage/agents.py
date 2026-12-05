from agents import Agent, handoff

from support_triage.guardrails import (
    response_policy_guardrail,
    support_request_guardrail,
)
from support_triage.tools import (
    create_technical_ticket,
    lookup_account_record,
    lookup_billing_record,
    lookup_technical_record,
)


COMMON_GUARDRAILS = [response_policy_guardrail]

billing_agent = Agent(
    name="Billing Support",
    handoff_description="Handles invoices, charges, subscriptions, and billing questions.",
    instructions=(
        "You are a billing support specialist. Answer only billing questions. "
        "Use lookup_billing_record for account-specific billing facts. The demo tool "
        "returns synthetic read-only data. Never claim a payment, refund, or plan change "
        "has been made; explain the next safe step instead."
    ),
    tools=[lookup_billing_record],
    output_guardrails=COMMON_GUARDRAILS,
)

technical_agent = Agent(
    name="Technical Support",
    handoff_description="Handles product troubleshooting, bugs, and technical issues.",
    instructions=(
        "You are a technical support specialist. Ask focused follow-up questions when "
        "needed. Use lookup_technical_record for synthetic diagnostics. You may offer "
        "to open a simulated ticket with create_technical_ticket; do not claim a real "
        "ticket was filed outside this demo."
    ),
    tools=[lookup_technical_record, create_technical_ticket],
    output_guardrails=COMMON_GUARDRAILS,
)

account_agent = Agent(
    name="Account Management",
    handoff_description="Handles profile, sign-in, access, and account settings questions.",
    instructions=(
        "You are an account management specialist. Use lookup_account_record for "
        "synthetic account facts. Never ask a customer to share a password, one-time "
        "code, full payment-card number, or recovery secret. Do not claim to change "
        "account settings."
    ),
    tools=[lookup_account_record],
    output_guardrails=COMMON_GUARDRAILS,
)

router_agent = Agent(
    name="Support Router",
    instructions=(
        "Classify each request and hand it off to exactly one specialist: Billing "
        "Support for payments/invoices/subscriptions; Technical Support for product "
        "problems; Account Management for sign-in/profile/access. If the intent is "
        "unclear, ask one concise clarifying question instead of guessing. For requests "
        "that span areas, choose the main issue and mention the appropriate next step."
    ),
    handoffs=[
        handoff(billing_agent),
        handoff(technical_agent),
        handoff(account_agent),
    ],
    input_guardrails=[support_request_guardrail],
    output_guardrails=COMMON_GUARDRAILS,
)
