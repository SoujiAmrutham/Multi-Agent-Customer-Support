import argparse
import asyncio
import os
import sys
from pathlib import Path
from uuid import uuid4

from agents import (
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
    Runner,
    SQLiteSession,
    RunConfig,
    flush_traces,
    trace,
)
from openai import AsyncOpenAI

from support_triage.agents import router_agent
from support_triage.tools import SupportContext

MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
DEFAULT_DB = Path(os.getenv("SUPPORT_TRIAGE_DB", "data/support_sessions.db"))


def _extract_message_text(item: object) -> str:
    if not isinstance(item, dict):
        return ""
    role = item.get("role")
    if role not in {"user", "assistant"}:
        return ""
    content = item.get("content", "")
    if isinstance(content, str):
        text = content
    elif isinstance(content, list):
        fragments = []
        for part in content:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                fragments.append(part["text"])
        text = " ".join(fragments)
    else:
        text = ""
    return f"{role}: {text}" if text else ""


async def _summarize(session: SQLiteSession) -> str:
    items = await session.get_items()
    transcript = "\n".join(filter(None, (_extract_message_text(item) for item in items)))
    if not transcript:
        return "There are no messages in this support session yet."

    async with AsyncOpenAI() as client:
        response = await client.responses.create(
            model=MODEL,
            instructions=(
                "Summarize this customer support conversation in three concise bullets. "
                "Include the issue, what was checked, and any next step. Do not invent actions."
            ),
            input=transcript,
        )
    return response.output_text


async def _run(args: argparse.Namespace) -> int:
    session_id = args.session_id or f"support-{uuid4().hex[:12]}"
    args.db.parent.mkdir(parents=True, exist_ok=True)
    session = SQLiteSession(session_id, str(args.db))
    context = SupportContext(customer_id=args.customer_id, session_id=session_id)
    run_config = RunConfig(
        model=MODEL,
        workflow_name="Customer Support Triage",
        trace_include_sensitive_data=False,
    )

    print(f"Support session: {session_id}")
    print("Type /summary for a Responses API recap, /quit to exit.")
    try:
        while True:
            try:
                message = input("\nYou: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not message:
                continue
            if message.lower() in {"/quit", "/exit"}:
                break
            if message.lower() == "/summary":
                try:
                    print(f"\nSummary:\n{await _summarize(session)}")
                except Exception as exc:
                    print(f"Summary failed: {exc}", file=sys.stderr)
                continue

            try:
                with trace("Customer Support Triage", group_id=session_id):
                    result = await Runner.run(
                        router_agent,
                        message,
                        context=context,
                        session=session,
                        run_config=run_config,
                    )
                print(f"\nSupport: {result.final_output}")
            except InputGuardrailTripwireTriggered:
                print(
                    "\nSupport: I can't help with requests to reveal credentials or override "
                    "safety instructions. Please describe the account or product issue instead."
                )
            except OutputGuardrailTripwireTriggered:
                print(
                    "\nSupport: I can't confirm that action or share that information. "
                    "Please contact support for a verified next step."
                )
            except Exception as exc:
                print(f"\nSupport request failed: {exc}", file=sys.stderr)
            finally:
                flush_traces()
    finally:
        session.close()
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-agent customer support triage")
    parser.add_argument("--session-id", help="Resume a prior SQLite-backed session")
    parser.add_argument(
        "--customer-id",
        default="demo-customer",
        help="Authenticated customer reference for the local demo tools",
    )
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite session database")
    args = parser.parse_args()

    if not os.getenv("OPENAI_API_KEY"):
        parser.error("Set OPENAI_API_KEY before starting the support assistant.")
    try:
        raise SystemExit(asyncio.run(_run(args)))
    except KeyboardInterrupt:
        raise SystemExit(130)
