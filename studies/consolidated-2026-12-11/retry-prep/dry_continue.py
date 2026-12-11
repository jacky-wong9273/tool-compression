"""Load DEEPSEEK_API_KEY the same way thinking-on apply_local_provider_key does, then dry-inspect.

Never prints the key or secret file contents.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

KEY_ENV = "DEEPSEEK_API_KEY"
KEY_FILE = Path(r"C:\Users\jackywong\Projects\tool-compression\studies\clean-start-usx\.secrets\deepseek_api_key")
WORKTREE = Path(r"C:\Users\jackywong\Projects\tool-compression-53204afc")
PYTHON = Path(r"C:\Users\jackywong\Projects\tool-compression\.venv\Scripts\python.exe")
_KEY_FILE_LIMIT = 4096


def parse_provider_key_text(text: str) -> str | None:
    values: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if line.startswith(f"{KEY_ENV}="):
            value = line.split("=", 1)[1].strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
                value = value[1:-1]
            values.append(value.strip())
            continue
        if "=" in line:
            return None
        values.append(line)
    if len(values) != 1:
        return None
    key = values[0].strip()
    if not key or key == KEY_ENV:
        return None
    return key


def apply_local_provider_key(environ) -> str:
    if KEY_ENV in environ:
        if str(environ.get(KEY_ENV) or "").strip():
            return "environment"
        return "missing"
    try:
        if not KEY_FILE.is_file() or KEY_FILE.stat().st_size > _KEY_FILE_LIMIT:
            return "missing"
        text = KEY_FILE.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return "missing"
    key = parse_provider_key_text(text)
    if not key:
        return "rejected"
    environ[KEY_ENV] = key
    return "file"


def main() -> int:
    environ = os.environ.copy()
    source = apply_local_provider_key(environ)
    print(f"provider_key_source={source}")
    if source in {"missing", "rejected"}:
        print("refusing_to_start: provider key not loaded")
        return 2
    environ["HF_HUB_OFFLINE"] = "1"
    environ["TRANSFORMERS_OFFLINE"] = "1"
    environ["SERPAPI_API_KEY"] = ""
    environ["PYTHONPATH"] = "src"
    args = [
        str(PYTHON),
        "-m",
        "tool_compression.clean_start",
        "run",
        "--full",
        "--thinking",
        "off",
        "--memory-prereqs",
        "matched",
        "--ceiling-usd",
        "68.54",
        "--bfcl-root",
        r"C:\Users\jackywong\gorilla",
        "--continue-from",
        r"C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc",
        "--out",
        r"C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191",
    ]
    print("cwd=" + str(WORKTREE))
    print("python=" + str(PYTHON))
    print("argv=" + " ".join(args))
    completed = subprocess.run(args, cwd=str(WORKTREE), env=environ)
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
