"""Keep credentials out of anything that is sent to a model."""

from __future__ import annotations

import re
from fnmatch import fnmatch
from pathlib import Path

_SECRET_NAMES = (
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.pfx",
    "*.p12",
    "id_rsa*",
    "id_ed25519*",
    "credentials.json",
    "secrets.*",
    ".npmrc",
    ".pypirc",
    ".netrc",
)
_TEMPLATE_NAMES = (".env.example", ".env.sample", ".env.template")

_ASSIGNMENT = re.compile(
    r"""(?ix)
    ([\w-]*(?:api[_-]?key|secret|password|passwd|token)[\w-]*["']?\s*[:=]\s*)
    (["'][^"'\n]{4,}["']|[A-Za-z0-9_\-./+]{12,})
    """
)
_KNOWN_KEY = re.compile(
    r"\b(sk-[A-Za-z0-9_\-]{16,}|AIza[0-9A-Za-z_\-]{30,}|gsk_[A-Za-z0-9]{16,}"
    r"|gh[pousr]_[A-Za-z0-9]{20,})"
)


def is_secret_file(path: str | Path) -> bool:
    name = Path(path).name.lower()
    if name in _TEMPLATE_NAMES:
        return False
    return any(fnmatch(name, pattern) for pattern in _SECRET_NAMES)


def redact(text: str) -> str:
    text = _ASSIGNMENT.sub(r"\1[redacted]", text)
    return _KNOWN_KEY.sub("[redacted]", text)
