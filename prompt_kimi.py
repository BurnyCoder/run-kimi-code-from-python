#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from typing import Any

RESUME_HINT_PREFIX = "To resume this session:"


class KimiCliError(RuntimeError):
    """Base exception for Kimi CLI invocation failures."""


class KimiCliRetryableError(KimiCliError):
    """Raised when Kimi returns a retryable exit code."""


@dataclass(slots=True)
class KimiResponse:
    message: str
    messages: list[dict[str, Any]]
    returncode: int
    stderr: str


def _content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                text = item.get("text")
                if isinstance(text, str):
                    parts.append(text)
        return "".join(parts)
    return ""


def _parse_stdout(stdout: str) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = []
    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(RESUME_HINT_PREFIX):
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(message, dict):
            messages.append(message)
    return messages


def prompt_kimi(
    prompt: str,
    *,
    kimi_bin: str = "kimi",
    model: str | None = None,
    work_dir: str | None = None,
) -> KimiResponse:
    cmd = [kimi_bin, "--print", "--output-format", "stream-json", "--prompt", prompt]
    if model:
        cmd.extend(["--model", model])

    completed = subprocess.run(
        cmd,
        cwd=work_dir,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    messages = _parse_stdout(completed.stdout)
    assistant_messages = [
        _content_to_text(message.get("content"))
        for message in messages
        if message.get("role") == "assistant"
    ]
    final_message = next((text for text in reversed(assistant_messages) if text), "")

    if completed.returncode == 75:
        detail = final_message or completed.stderr.strip() or "retryable Kimi CLI failure"
        raise KimiCliRetryableError(detail)

    if completed.returncode != 0:
        detail = final_message or completed.stderr.strip() or "Kimi CLI failed"
        raise KimiCliError(f"{detail} (exit code {completed.returncode})")

    if not final_message:
        raise KimiCliError("Kimi CLI returned success but no assistant message was parsed")

    return KimiResponse(
        message=final_message,
        messages=messages,
        returncode=completed.returncode,
        stderr=completed.stderr,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Prompt Kimi Code CLI from Python.")
    parser.add_argument(
        "prompt",
        nargs="?",
        help="Prompt text. If omitted, the script reads from stdin.",
    )
    parser.add_argument(
        "--model",
        help="Optional Kimi model override, passed through to `kimi --model`.",
    )
    parser.add_argument(
        "--kimi-bin",
        default="kimi",
        help="Path to the Kimi CLI binary. Default: kimi",
    )
    parser.add_argument(
        "--work-dir",
        help="Optional working directory for the Kimi process.",
    )
    args = parser.parse_args()

    prompt = args.prompt if args.prompt is not None else sys.stdin.read()
    prompt = prompt.strip()
    if not prompt:
        parser.error("prompt is required either as an argument or via stdin")

    response = prompt_kimi(
        prompt,
        kimi_bin=args.kimi_bin,
        model=args.model,
        work_dir=args.work_dir,
    )
    print(response.message)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
