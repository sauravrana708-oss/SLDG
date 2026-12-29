"""Copilot-backed career chat with no workspace tools or automatic student context."""

import asyncio
import importlib.util
import os
import shutil
import subprocess
from functools import lru_cache


MAX_CONTEXT_MESSAGES = 12
DEFAULT_MODEL = "gpt-4.1"

SYSTEM_MESSAGE = """
You are SLDG Copilot, a supportive career-guidance assistant for students.
Give practical, age-appropriate guidance in the language the student uses.
Do not claim to know the student's profile, resume, grades, location, or budget
unless the student includes those details in this conversation. Never invent
college fees, rankings, placements, admission rules, deadlines, or job
guarantees; direct students to current official sources for those facts.
Career-interest results are exploratory, not a validated diagnosis. Do not ask
for passwords, identity documents, or other unnecessary sensitive information.
You have no tools and cannot inspect SLDG files or databases.
"""


class CopilotAssistantError(Exception):
    """A Copilot SDK request could not produce an assistant response."""


def build_copilot_prompt(messages):
    """Serialize only the recent chat transcript; profile and resume stay local."""
    recent_messages = messages[-MAX_CONTEXT_MESSAGES:]
    transcript = []
    for message in recent_messages:
        role = "Student" if message["role"] == "user" else "Copilot"
        transcript.append(f"{role}: {message['content']}")
    return "Continue this conversation with a helpful response:\n" + "\n".join(transcript)


@lru_cache(maxsize=1)
def copilot_setup_status():
    """Return ready only when the SDK and an authenticated Copilot credential exist."""
    if importlib.util.find_spec("copilot") is None:
        return "sdk_missing"

    if any(
        os.environ.get(name)
        for name in ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
    ):
        return "ready"

    executable = shutil.which("copilot")
    if not executable:
        return "cli_missing"

    try:
        version = subprocess.run(
            [executable, "--version"],
            capture_output=True,
            check=False,
            timeout=5,
            text=True,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "cli_missing"
    if version.returncode != 0:
        return "cli_missing"

    try:
        auth_status = subprocess.run(
            [executable, "auth", "status"],
            capture_output=True,
            check=False,
            timeout=8,
            text=True,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "signin_required"
    return "ready" if auth_status.returncode == 0 else "signin_required"


async def _generate_copilot_reply(messages):
    from copilot import CopilotClient, JsonRpcError
    from copilot.session_events import AssistantMessageData

    model = os.environ.get("SLDG_COPILOT_MODEL", DEFAULT_MODEL)
    try:
        async with CopilotClient(mode="empty") as client:
            async with await client.create_session(
                model=model,
                system_message={"mode": "append", "content": SYSTEM_MESSAGE},
                tools={"available_tools": []},
            ) as session:
                response = await session.send_and_wait(
                    build_copilot_prompt(messages),
                    max_tool_turns=0,
                    timeout=90,
                )
    except (JsonRpcError, OSError, RuntimeError, TimeoutError) as error:
        raise CopilotAssistantError(
            f"GitHub Copilot could not complete this request: {error}"
        ) from error

    if response is None or not isinstance(response.data, AssistantMessageData):
        raise CopilotAssistantError(
            "GitHub Copilot completed without returning an assistant message."
        )
    answer = response.data.content.strip()
    if not answer:
        raise CopilotAssistantError(
            "GitHub Copilot returned an empty response. Please try again."
        )
    return answer


def generate_copilot_reply(messages):
    """Run one isolated, tool-free Copilot turn from the Streamlit request thread."""
    return asyncio.run(_generate_copilot_reply(messages))
