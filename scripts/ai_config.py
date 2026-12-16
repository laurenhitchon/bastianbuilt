"""Shared AI model configuration.

Import this to get one consistent model and credential across every script here
— the same role scripts/ai-request.sh plays for the shell scripts.

Requests go straight to the Anthropic API with the official anthropic SDK, so
structured outputs, vision and prompt caching are all first-party.

The key is read only from PERSONAL_ANTHROPIC_API_KEY. The PERSONAL_ prefix is
deliberate: these scripts must not pick up a key exported in the shell under a
standard name (ANTHROPIC_API_KEY) for other work, so they never read that.

There is no fallback here. The shell scripts fall back to OpenRouter's chat
completions API, which does not take the same request (structured outputs,
image blocks and cached system blocks) these scripts send.

Environment overrides:
    PERSONAL_ANTHROPIC_API_KEY   personal Anthropic API key (required)
    AI_MODEL                     default: claude-opus-5
    AI_EFFORT                    low | medium | high | xhigh | max (default: high)
    AI_MAX_TOKENS                output ceiling per request (default: 16000)

    AI_MODEL=claude-sonnet-5 python3 ./scripts/enrich_projects.py
"""

from __future__ import annotations

import os
from dataclasses import dataclass

# Single source of truth for the default model. Change it here once and every
# script that imports this picks it up.
MODEL = os.environ.get('AI_MODEL') or os.environ.get('ANTHROPIC_MODEL') or 'claude-opus-5'

# Effort controls how much the model thinks and spends per request. `high` is
# the API default; `medium` is a cheaper step down that suits short structured
# extraction, `xhigh`/`max` are for genuinely hard reasoning.
VALID_EFFORTS = ('low', 'medium', 'high', 'xhigh', 'max')
EFFORT = os.environ.get('AI_EFFORT') or os.environ.get('ANTHROPIC_EFFORT') or 'high'

if EFFORT not in VALID_EFFORTS:
    raise SystemExit(f'AI_EFFORT must be one of {", ".join(VALID_EFFORTS)} (got {EFFORT!r})')

# Thinking is on by default on claude-opus-5, and max_tokens caps thinking plus
# response text together — so this needs headroom above the size of the answer.
try:
    MAX_TOKENS = int(os.environ.get('AI_MAX_TOKENS') or os.environ.get('ANTHROPIC_MAX_TOKENS') or '16000')
except ValueError:
    raise SystemExit('AI_MAX_TOKENS must be an integer')


@dataclass(frozen=True)
class Target:
    """Where a request goes, and under what model name."""

    label: str
    api_key: str
    model: str


def resolve_target() -> Target:
    """The Anthropic API with the personal key, or exit with what to set.

    An `anthropic/` prefix on AI_MODEL is dropped, so an override written for
    a router still works. Any other prefix names a model Anthropic does not
    serve.
    """
    api_key = os.environ.get('PERSONAL_ANTHROPIC_API_KEY')
    if not api_key:
        raise SystemExit(
            'No AI provider configured. Set PERSONAL_ANTHROPIC_API_KEY to your personal\n'
            'Anthropic API key:\n\n'
            '    export PERSONAL_ANTHROPIC_API_KEY=...\n'
        )

    model = MODEL.split('/', 1)[1] if MODEL.startswith('anthropic/') else MODEL
    if '/' in model:
        raise SystemExit(f'AI_MODEL is {MODEL!r}, which is not an Anthropic model id.')

    return Target(label=f'Anthropic ({model})', api_key=api_key, model=model)
