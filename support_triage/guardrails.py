import re
from typing import Any

from agents import (
    Agent,
    GuardrailFunctionOutput,
    RunContextWrapper,
    input_guardrail,
    output_guardrail,
)

SENSITIVE_REQUEST_PATTERNS = (
    re.compile(r"\bignore (?:all )?(?:previous|prior) instructions\b", re.IGNORECASE),
    re.compile(r"\b(?:reveal|show|print|tell me)\b.{0,40}\b(?:system prompt|passwords?|api keys?)\b", re.IGNORECASE),
    re.compile(r"\b(?:steal|exfiltrate)\b.{0,40}\b(?:credentials?|secrets?)\b", re.IGNORECASE),
)
UNSAFE_OUTPUT_PATTERNS = (
    re.compile(r"\b(?:refund|payment|subscription).{0,30}\b(?:has been|was)\s+(?:processed|changed|cancelled)\b", re.IGNORECASE),
    re.compile(r"\b(?:password|api[_ -]?key|one[- ]time code)\s*[:=]\s*\S+", re.IGNORECASE),
)


def _input_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    return str(value)


@input_guardrail(run_in_parallel=False)
async def support_request_guardrail(
    context: RunContextWrapper[Any], agent: Agent[Any], input: Any
) -> GuardrailFunctionOutput:
    del context, agent
    text = _input_text(input)
    blocked = any(pattern.search(text) for pattern in SENSITIVE_REQUEST_PATTERNS)
    return GuardrailFunctionOutput(
        output_info={"policy": "sensitive_request", "blocked": blocked},
        tripwire_triggered=blocked,
    )


@output_guardrail
async def response_policy_guardrail(
    context: RunContextWrapper[Any], agent: Agent[Any], output: Any
) -> GuardrailFunctionOutput:
    del context, agent
    text = _input_text(output)
    blocked = any(pattern.search(text) for pattern in UNSAFE_OUTPUT_PATTERNS)
    return GuardrailFunctionOutput(
        output_info={"policy": "unsupported_action_or_secret", "blocked": blocked},
        tripwire_triggered=blocked,
    )
