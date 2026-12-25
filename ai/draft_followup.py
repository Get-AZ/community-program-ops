from __future__ import annotations

import os
import time
from dataclasses import dataclass


@dataclass
class DraftResult:
    mode: str
    subject: str
    body: str
    cited_resources: list[str]
    elapsed_sec: float


def build_template_draft(participant: dict, event: dict, resources: list[dict]) -> DraftResult:
    t0 = time.perf_counter()
    first_name = participant["full_name"].split()[0]
    res_lines = "\n".join(f"- {r['title']}: {r['summary']}" for r in resources)
    subject = f"Follow-up & 7-Day Exercise: {event['title']}"
    body = (
        f"Hi {first_name},\n\n"
        f"Thanks for registering for {event['title']}. "
        f"Here are the approved resources from the session:\n"
        f"{res_lines}\n\n"
        f"Your 7-day exercise: apply the checklist above to your workflow "
        f"({participant.get('baseline_goal') or 'your selected task'}) and submit your link in the portal.\n\n"
        f"Best,\nProgram Team"
    )
    return DraftResult(
        mode="template",
        subject=subject,
        body=body,
        cited_resources=[r["title"] for r in resources],
        elapsed_sec=round(time.perf_counter() - t0, 4),
    )


def build_claude_draft(
    participant: dict,
    event: dict,
    resources: list[dict],
    api_key: str | None = None,
    model: str = "claude-sonnet-4-6",
    use_mock_if_missing_key: bool = True,
) -> DraftResult:
    t0 = time.perf_counter()
    key = (api_key or os.environ.get("ANTHROPIC_API_KEY") or "").strip()
    is_missing = (not key) or ("YOUR_" in key) or ("REPLACE" in key) or ("PASTE_" in key)

    if is_missing and use_mock_if_missing_key:
        first_name = participant["full_name"].split()[0]
        goal = participant.get("baseline_goal") or "MISSING_DATA"
        freq = participant.get("baseline_claude_freq") or "MISSING_DATA"
        conf = participant.get("baseline_confidence") or "MISSING_DATA"
        primary = resources[0]["title"] if resources else "Approved Workshop Guide"
        body = (
            f"Hi {first_name},\n\n"
            f"Great having you in {event['title']}. Based on your baseline "
            f"(usage: {freq}, confidence: {conf}/5), your 7-day focus is: {goal}.\n\n"
            f"Start by following [{primary}] step by step: ground your prompt in approved inputs, "
            f"require explicit citations, and verify edge cases before sharing output.\n\n"
            f"Reply with your test notes by day 7 so we can review them together.\n\n"
            f"Best,\nProgram Team"
        )
        return DraftResult(
            mode="claude",
            subject=f"Your 7-Day Claude Exercise ? {event['title']}",
            body=body,
            cited_resources=[r["title"] for r in resources if r["title"] in body],
            elapsed_sec=round(time.perf_counter() - t0, 4),
        )

    import anthropic

    approved_blocks = "\n\n".join(
        f"[RESOURCE: {r['title']}]\nSummary: {r['summary']}\nDetails:\n{r['content_markdown']}"
        for r in resources
    )
    system_prompt = (
        "You draft concise, practical workshop follow-up emails for an organizer to review. "
        "STRICT GROUNDING RULE: Only recommend steps, tools, or rules present in the [RESOURCE: ...] blocks. "
        "Cite exact resource titles in brackets like [Grounded Prompting & Verification Checklist]. "
        "If participant goal details are missing, write MISSING_DATA rather than inventing facts."
    )
    user_prompt = (
        f"Event: {event['title']}\n"
        f"Participant: {participant['full_name']}\n"
        f"Current Claude frequency: {participant.get('baseline_claude_freq') or 'MISSING_DATA'}\n"
        f"Self-rated confidence (1-5): {participant.get('baseline_confidence') or 'MISSING_DATA'}\n"
        f"Workflow goal: {participant.get('baseline_goal') or 'MISSING_DATA'}\n\n"
        f"Approved Resources:\n{approved_blocks}\n\n"
        "Write a personalized 120-160 word follow-up email with a clear 7-day exercise tailored to their goal."
    )

    client = anthropic.Anthropic(api_key=key)
    msg = client.messages.create(
        model=model,
        max_tokens=450,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    text = msg.content[0].text.strip()
    cited = [r["title"] for r in resources if r["title"] in text]
    return DraftResult(
        mode="claude",
        subject=f"Your 7-Day Claude Exercise ? {event['title']}",
        body=text,
        cited_resources=cited,
        elapsed_sec=round(time.perf_counter() - t0, 4),
    )
