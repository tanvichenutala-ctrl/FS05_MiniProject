"""Configuration helpers for the local training application."""

from pathlib import Path
import os


BACKEND_ROOT = Path(__file__).resolve().parents[1]

# Read simple KEY=value entries from the local ignored file without requiring a
# third-party loader. Shell-provided environment values always take precedence.
_ENV_FILE = BACKEND_ROOT / ".env"
if _ENV_FILE.exists():
    for _line in _ENV_FILE.read_text(encoding="utf-8").splitlines():
        _line = _line.strip()
        if not _line or _line.startswith("#") or "=" not in _line:
            continue
        _key, _value = _line.split("=", 1)
        _key, _value = _key.strip(), _value.strip().strip("\"'")
        if _key and _key not in os.environ:
            os.environ[_key] = _value


def prompt_text(name: str) -> str:
    return (BACKEND_ROOT / "prompts" / name).read_text(encoding="utf-8")
