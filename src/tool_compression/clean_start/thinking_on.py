"""Local thinking-on full fly. The thinking-off policy and ceiling floor stay put.

Nothing here contacts a provider. The key helper returns a source label and
never the key. A thinking-off ``run.json`` is refused before a resume or a copy.
"""

from __future__ import annotations

from pathlib import Path
import json
import os
import subprocess

from tool_compression.clean_start.editor_s import S_RULES_VERSION
from tool_compression.clean_start.editor_x import X_RULES_VERSION
from tool_compression.clean_start.full import THINKING_ON_SLOT_SHA256
from tool_compression.clean_start.pilot import study_dir
from tool_compression.clean_start.pin import BFCL_COMMIT, RATE_CARD_ID, REQUEST_MODEL, TEMPERATURE
from tool_compression.clean_start import runner as sender
from tool_compression.clean_start.runner import FULL_FLY_POLICY, THINKING_ON_FULL_FLY_POLICY

KEY_ENV = "DEEPSEEK_API_KEY"
KEY_FILE = "studies/clean-start-usx/.secrets/deepseek_api_key"
LOCK_FILE = Path("full") / "thinking-on.json"
MINILM_REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
MINILM_REPO = "sentence-transformers/all-MiniLM-L6-v2"
OFFLINE_FLAGS = ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")
_KEY_FILE_LIMIT = 4096


def local_secrets_path() -> Path:
    return study_dir() / ".secrets" / "deepseek_api_key"


def parse_provider_key_text(text: str) -> str | None:
    """One key from a secrets file. ``None`` when the file is not that shape.

    Accepts a raw line, ``DEEPSEEK_API_KEY=...``, or ``export DEEPSEEK_API_KEY=...``,
    with optional matching quotes. Blank lines and ``#`` comments are ignored.
    Any other assignment, or more than one key line, is rejected.
    """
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


def _read_secret(path: Path) -> str | None:
    try:
        if not path.is_file() or path.stat().st_size > _KEY_FILE_LIMIT:
            return None
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def apply_local_provider_key(environ=None) -> str:
    """Set ``DEEPSEEK_API_KEY`` from the gitignored file only when it is unset.

    Returns ``environment``, ``file``, ``missing``, or ``rejected``. The key
    itself is not returned. An empty variable is not a key and does not fall
    through to the file.
    """
    environ = os.environ if environ is None else environ
    if KEY_ENV in environ:
        if str(environ.get(KEY_ENV) or "").strip():
            return "environment"
        return "missing"
    text = _read_secret(local_secrets_path())
    if text is None:
        return "missing"
    key = parse_provider_key_text(text)
    if not key:
        return "rejected"
    environ[KEY_ENV] = key
    return "file"


def thinking_request_problems() -> list[str]:
    """Fail closed unless thinking-on is actually enabled and thinking-off is unchanged."""
    tools = [{
        "type": "function",
        "function": {
            "name": "noop",
            "description": "n",
            "parameters": {"type": "object", "properties": {}},
        },
    }]
    try:
        enabled = sender.request_body([{"role": "user", "content": "probe"}], tools, "on")
        disabled = sender.request_body([{"role": "user", "content": "probe"}], [], "off")
    except (TypeError, ValueError, RuntimeError):
        return ["thinking_request_rejected"]
    problems = []
    if enabled.get("model") != REQUEST_MODEL:
        problems.append("request_model")
    if enabled.get("thinking") != {"type": "enabled"}:
        problems.append("thinking_not_enabled")
    if "max_tokens" in enabled:
        problems.append("max_tokens_present")
    if enabled.get("temperature") != TEMPERATURE:
        problems.append("temperature")
    if "reasoning_effort" in enabled:
        problems.append("reasoning_effort_sent")
    if disabled.get("thinking") != {"type": "disabled"} or disabled.get("model") != REQUEST_MODEL:
        problems.append("thinking_off_field_changed")
    if (
        FULL_FLY_POLICY.name != "deadline-20s-retry-60s-skip"
        or FULL_FLY_POLICY.attempt_deadlines != (20.0, 60.0)
    ):
        problems.append("thinking_off_policy_changed")
    if THINKING_ON_FULL_FLY_POLICY.attempt_deadlines == FULL_FLY_POLICY.attempt_deadlines:
        problems.append("thinking_on_deadline_matches_thinking_off")
    return problems


def thinking_off_ledger_reason(out_dir: Path) -> str | None:
    """Refuse a thinking-off ``run.json``. A missing file is not a ledger.

    A dry thinking-on plan (thinking on, provider not contacted) is not refused,
    so the same new directory can be planned twice. A contacted run is accepted
    only when it records ``thinking_on`` in its identity.
    """
    path = Path(out_dir) / "run.json"
    if not path.exists():
        return None
    try:
        prior = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "thinking_on_out_unreadable"
    if not isinstance(prior, dict):
        return "thinking_on_out_unreadable"
    modes = prior.get("thinking_modes_authorized")
    identity = prior.get("identity") if isinstance(prior.get("identity"), dict) else {}
    contacted = bool(prior.get("provider_contacted"))
    if modes == ["on"] and identity.get("thinking_on") is True:
        return None
    if modes == ["on"] and not contacted:
        return None
    if modes is None and not contacted and not identity:
        return None
    return "thinking_on_refuses_thinking_off_ledger"


def huggingface_hub_dir(environ) -> Path:
    if environ.get("HF_HUB_CACHE"):
        return Path(environ["HF_HUB_CACHE"])
    if environ.get("HUGGINGFACE_HUB_CACHE"):
        return Path(environ["HUGGINGFACE_HUB_CACHE"])
    if environ.get("HF_HOME"):
        return Path(environ["HF_HOME"]) / "hub"
    return Path.home() / ".cache" / "huggingface" / "hub"


def minilm_snapshot_dir(environ) -> Path:
    folder = "models--" + MINILM_REPO.replace("/", "--")
    return huggingface_hub_dir(environ) / folder / "snapshots" / MINILM_REVISION


def minilm_problems(environ) -> list[str]:
    snap = minilm_snapshot_dir(environ)
    if not snap.is_dir():
        return [f"minilm_snapshot_missing:{MINILM_REVISION}"]
    try:
        names = {path.name for path in snap.iterdir()}
    except OSError:
        return [f"minilm_snapshot_unreadable:{MINILM_REVISION}"]
    if "config.json" not in names or not ({"model.safetensors", "pytorch_model.bin"} & names):
        return [f"minilm_snapshot_incomplete:{MINILM_REVISION}"]
    return []


def _git_head(root: Path) -> str | None:
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0:
        return None
    head = completed.stdout.strip()
    return head or None


def gorilla_commit_problems(bfcl_root: Path | None, rev_parse=None) -> list[str]:
    if bfcl_root is None:
        return ["bfcl_root_missing"]
    root = Path(bfcl_root)
    if not root.exists():
        return ["bfcl_root_missing"]
    head = (rev_parse or _git_head)(root)
    if head is None:
        return ["bfcl_commit_unverified"]
    if head != BFCL_COMMIT:
        return [f"bfcl_commit_mismatch:{head}"]
    return []


def offline_flag_problems(environ) -> list[str]:
    problems = []
    for name in OFFLINE_FLAGS:
        if str(environ.get(name) or "") != "1":
            problems.append(f"offline_flag_required:{name}=1")
    return problems


def thinking_on_live_gates(bfcl_root: Path | None, environ=None) -> list[str]:
    """Checks that do not read a key and do not contact a provider."""
    environ = os.environ if environ is None else environ
    problems = []
    problems.extend(offline_flag_problems(environ))
    problems.extend(minilm_problems(environ))
    problems.extend(gorilla_commit_problems(bfcl_root))
    if str(environ.get("SERPAPI_API_KEY") or "").strip():
        problems.append("serpapi_key_set")
    return problems


def lock_problems(payload: dict) -> list[str]:
    described = THINKING_ON_FULL_FLY_POLICY.describe()
    expected = {
        "study": "clean-start-usx",
        "official_settlement": False,
        "thinking": "on",
        "arms": ["U", "S", "X", "SX"],
        "editors": {"S": S_RULES_VERSION, "X": X_RULES_VERSION},
        "scoring": 3127,
        "prerequisites": 111,
        "conversations": 3238,
        "slots": 12952,
        "slot_sha256": THINKING_ON_SLOT_SHA256,
        "request_model": REQUEST_MODEL,
        "retired_route_alias_not_sent": "deepseek-v4-flash",
        "temperature": str(TEMPERATURE),
        "max_tokens_sent": False,
        "thinking_field": {"type": "enabled"},
        "reasoning_effort_sent": False,
        "rate_card": RATE_CARD_ID,
        "send_policy": THINKING_ON_FULL_FLY_POLICY.name,
        "attempt_deadlines_seconds": described["attempt_deadlines_seconds"],
        "ceiling_floor_applies": False,
        "thinking_off_policy": FULL_FLY_POLICY.name,
        "thinking_off_deadlines_seconds": list(FULL_FLY_POLICY.attempt_deadlines),
        "minilm_revision": MINILM_REVISION,
        "bfcl_commit": BFCL_COMMIT,
        "key_env": KEY_ENV,
        "key_file": KEY_FILE,
        "fresh_out_required": True,
        "resume_of_thinking_off": False,
    }
    problems = []
    for key, value in expected.items():
        if payload.get(key) != value:
            problems.append(key)
    if payload.get("reasoning_effort_server_default") != "high":
        problems.append("reasoning_effort_server_default")
    return problems


def load_thinking_on_lock() -> dict:
    path = study_dir() / LOCK_FILE
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError("thinking-on lock unreadable") from exc
    if not isinstance(payload, dict):
        raise RuntimeError("thinking-on lock unreadable")
    problems = lock_problems(payload)
    if problems:
        raise RuntimeError("thinking-on lock drifted:" + ",".join(problems))
    return payload
