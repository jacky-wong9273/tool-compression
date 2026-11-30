"""Thinking-on full fly. No test reads a real provider key or opens a provider socket."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import os
import subprocess

import pytest

from tool_compression.clean_start.pin import BFCL_COMMIT, REQUEST_MODEL, TEMPERATURE
from tool_compression.clean_start.runner import (
    FULL_FLY_POLICY,
    THINKING_ON_FULL_FLY_POLICY,
    build_slots,
    execute,
    request_body,
)

HKT = ZoneInfo("Asia/Hong_Kong")
SATURDAY = datetime(2026, 11, 28, 12, 0, tzinfo=HKT)
PEAK = datetime(2026, 11, 30, 10, 0, tzinfo=HKT)
ON = ["run", "--full", "--thinking", "on", "--memory-prereqs", "matched"]


def _no_socket(monkeypatch):
    monkeypatch.setattr(
        "tool_compression.clean_start.__main__.authorized_transport",
        lambda: (_ for _ in ()).throw(AssertionError("socket")),
    )


def _clock():
    return datetime(2026, 11, 28, 4, 0, tzinfo=timezone.utc)


def _usage():
    return {
        "prompt_tokens": 1000,
        "prompt_cache_hit_tokens": 200,
        "prompt_cache_miss_tokens": 800,
        "completion_tokens": 50,
        "completion_tokens_details": {"reasoning_tokens": 40},
    }


class _Deadlined:
    enforces_deadline = True

    def __init__(self, payload):
        self.payload = payload
        self.bodies = []
        self.deadlines = []

    def __call__(self, body, deadline=None):
        self.bodies.append(body)
        self.deadlines.append(deadline)
        return self.payload


def test_thinking_off_policy_is_unchanged_and_thinking_on_is_longer():
    assert FULL_FLY_POLICY.name == "deadline-20s-retry-60s-skip"
    assert FULL_FLY_POLICY.attempt_deadlines == (20.0, 60.0)
    assert FULL_FLY_POLICY.exhausted == "skip"
    assert FULL_FLY_POLICY.skip_streak_limit == 2
    assert THINKING_ON_FULL_FLY_POLICY.name == "deadline-180s-retry-300s-skip"
    assert THINKING_ON_FULL_FLY_POLICY.attempt_deadlines == (180.0, 300.0)
    assert THINKING_ON_FULL_FLY_POLICY.exhausted == "skip"
    assert THINKING_ON_FULL_FLY_POLICY.skip_streak_limit == 2
    assert THINKING_ON_FULL_FLY_POLICY.backoff(0, TimeoutError()) == 0.0
    assert THINKING_ON_FULL_FLY_POLICY.name != FULL_FLY_POLICY.name


def test_request_shape_enables_thinking_and_leaves_effort_unset():
    from tool_compression.clean_start.thinking_on import thinking_request_problems

    body = request_body([{"role": "user", "content": "hi"}], [{"type": "function"}], "on")
    assert body["model"] == REQUEST_MODEL == "deepseek-flash"
    assert body["model"] != "deepseek-v4-flash"
    assert body["thinking"] == {"type": "enabled"}
    assert body["temperature"] == TEMPERATURE == 0.001
    assert "max_tokens" not in body
    assert "reasoning_effort" not in body
    assert thinking_request_problems() == []


def test_lock_file_matches_the_code():
    from tool_compression.clean_start.thinking_on import load_thinking_on_lock, lock_problems

    payload = load_thinking_on_lock()
    assert lock_problems(payload) == []
    drifted = dict(payload)
    drifted["send_policy"] = FULL_FLY_POLICY.name
    assert "send_policy" in lock_problems(drifted)


def test_key_file_is_used_only_when_the_environment_is_unset(tmp_path, monkeypatch):
    from tool_compression.clean_start import thinking_on

    secret = tmp_path / "deepseek_api_key"
    secret.write_text("export DEEPSEEK_API_KEY='local-test-key'\n", encoding="utf-8")
    monkeypatch.setattr(thinking_on, "local_secrets_path", lambda: secret)
    reads = {"n": 0}
    real_read = thinking_on._read_secret

    def counting(path):
        reads["n"] += 1
        return real_read(path)

    monkeypatch.setattr(thinking_on, "_read_secret", counting)
    present = {"DEEPSEEK_API_KEY": "from-env"}
    assert thinking_on.apply_local_provider_key(present) == "environment"
    assert reads["n"] == 0
    assert present["DEEPSEEK_API_KEY"] == "from-env"
    empty = {"DEEPSEEK_API_KEY": "  "}
    assert thinking_on.apply_local_provider_key(empty) == "missing"
    assert reads["n"] == 0
    absent = {}
    assert thinking_on.apply_local_provider_key(absent) == "file"
    assert reads["n"] == 1
    assert absent["DEEPSEEK_API_KEY"] == "local-test-key"
    assert "local-test-key" not in thinking_on.apply_local_provider_key.__doc__


@pytest.mark.parametrize("text, expected", [
    ("local-test-key\n", "local-test-key"),
    ("# comment\n\nDEEPSEEK_API_KEY=local-test-key\n", "local-test-key"),
    ("export DEEPSEEK_API_KEY=\"local-test-key\"\n", "local-test-key"),
    ("DEEPSEEK_API_KEY=one\nDEEPSEEK_API_KEY=two\n", None),
    ("OTHER=nope\n", None),
    ("", None),
    ("# only\n", None),
])
def test_secrets_file_parser(text, expected):
    from tool_compression.clean_start.thinking_on import parse_provider_key_text

    assert parse_provider_key_text(text) == expected


def test_live_gates_require_offline_minilm_and_the_gorilla_pin(tmp_path):
    from tool_compression.clean_start.thinking_on import (
        gorilla_commit_problems,
        minilm_problems,
        thinking_on_live_gates,
    )

    cache = tmp_path / "hub"
    snap = cache / "models--sentence-transformers--all-MiniLM-L6-v2" / "snapshots" / (
        "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
    )
    snap.mkdir(parents=True)
    (snap / "config.json").write_text("{}", encoding="utf-8")
    env = {"HF_HUB_CACHE": str(cache), "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}
    assert any(item.startswith("minilm_snapshot_incomplete") for item in minilm_problems(env))
    (snap / "model.safetensors").write_bytes(b"weights")
    assert minilm_problems(env) == []
    repo = tmp_path / "gorilla"
    repo.mkdir()
    subprocess.check_call(["git", "init"], cwd=repo)
    subprocess.check_call(["git", "config", "user.email", "test@example.com"], cwd=repo)
    subprocess.check_call(["git", "config", "user.name", "test"], cwd=repo)
    (repo / "README").write_text("x\n", encoding="utf-8")
    subprocess.check_call(["git", "add", "README"], cwd=repo)
    subprocess.check_call(["git", "commit", "-m", "x"], cwd=repo)
    mismatch = gorilla_commit_problems(repo)
    assert len(mismatch) == 1 and mismatch[0].startswith("bfcl_commit_mismatch:")
    assert BFCL_COMMIT not in mismatch[0]
    assert gorilla_commit_problems(repo, rev_parse=lambda _root: BFCL_COMMIT) == []
    assert thinking_on_live_gates(None, {"HF_HUB_CACHE": str(cache)}) == [
        "offline_flag_required:HF_HUB_OFFLINE=1",
        "offline_flag_required:TRANSFORMERS_OFFLINE=1",
        "bfcl_root_missing",
    ]
    blocked = dict(env)
    blocked["SERPAPI_API_KEY"] = "not-a-real-serpapi-key"
    assert "serpapi_key_set" in thinking_on_live_gates(repo, blocked)


def test_thinking_off_ledger_is_refused_and_a_thinking_on_plan_is_not(tmp_path):
    from tool_compression.clean_start.thinking_on import thinking_off_ledger_reason

    assert thinking_off_ledger_reason(tmp_path / "missing") is None
    off = tmp_path / "off"
    off.mkdir()
    (off / "run.json").write_text(json.dumps({
        "provider_contacted": True,
        "thinking_modes_authorized": ["off"],
        "identity": {"retry_policy": "deadline-20s-retry-60s-skip"},
    }), encoding="utf-8")
    assert thinking_off_ledger_reason(off) == "thinking_on_refuses_thinking_off_ledger"
    dry_on = tmp_path / "dry-on"
    dry_on.mkdir()
    (dry_on / "run.json").write_text(json.dumps({
        "provider_contacted": False,
        "thinking_modes_authorized": ["on"],
    }), encoding="utf-8")
    assert thinking_off_ledger_reason(dry_on) is None
    live_on = tmp_path / "live-on"
    live_on.mkdir()
    (live_on / "run.json").write_text(json.dumps({
        "provider_contacted": True,
        "thinking_modes_authorized": ["on"],
        "identity": {"thinking_on": True},
    }), encoding="utf-8")
    assert thinking_off_ledger_reason(live_on) is None
    claimed = tmp_path / "claimed"
    claimed.mkdir()
    (claimed / "run.json").write_text(json.dumps({
        "provider_contacted": True,
        "thinking_modes_authorized": ["on"],
        "identity": {},
    }), encoding="utf-8")
    assert thinking_off_ledger_reason(claimed) == "thinking_on_refuses_thinking_off_ledger"
    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "run.json").write_text("{", encoding="utf-8")
    assert thinking_off_ledger_reason(bad) == "thinking_on_out_unreadable"


def test_command_sheet_names_the_launch_commands():
    from tool_compression.clean_start.pilot import study_dir

    text = (study_dir() / "THINKING-ON.md").read_text(encoding="utf-8")
    for needle in (
        "DEEPSEEK_API_KEY",
        "studies/clean-start-usx/.secrets/deepseek_api_key",
        "HF_HUB_OFFLINE=1",
        "TRANSFORMERS_OFFLINE=1",
        "--ceiling-usd",
        "--thinking on",
        "--resume",
        "deadline-180s-retry-300s-skip",
        "deadline-20s-retry-60s-skip",
        "live-53204afc",
        "live-ae57892d",
        "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
        "6ea57973c7a6097fd7c5915698c54c17c5b1b6c8",
        "deepseek-flash",
        "deepseek-v4-flash",
        "official_settlement",
        "68.54",
        "does not apply",
        "--bfcl-root",
        "unset SERPAPI_API_KEY",
    ):
        assert needle in text, needle
    assert "sk-" not in text
    assert "<your key>" in text


def test_one_slot_persists_thinking_on_and_does_not_add_reasoning_twice(tmp_path):
    case = {
        "id": "multiple_0",
        "category": "multiple",
        "question": [[{"role": "user", "content": "q"}]],
        "function": [{
            "name": "echo",
            "description": "Echo a value.",
            "parameters": {
                "type": "dict",
                "properties": {"value": {"type": "string", "description": "A value."}},
                "required": ["value"],
            },
        }],
    }
    payload = {
        "choices": [{"message": {
            "role": "assistant",
            "content": "done",
            "reasoning_content": "because",
        }}],
        "usage": _usage(),
    }
    script = _Deadlined(payload)
    slots = [slot for slot in build_slots([case], ("on",)) if slot["arm"] == "U"]
    result = execute(
        [case], slots, tmp_path, script,
        ceiling_usd=Decimal("1"), thinking_modes=("on",), clock=_clock,
        policy=THINKING_ON_FULL_FLY_POLICY,
    )
    assert result["complete"] is True
    assert script.deadlines == [180.0]
    body = script.bodies[0]
    assert body["thinking"] == {"type": "enabled"}
    assert body["model"] == "deepseek-flash"
    assert "max_tokens" not in body
    assert "reasoning_effort" not in body
    bill = json.loads((tmp_path / "bills.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert bill["thinking"] == "on"
    assert bill["reasoning_tokens"] == 40
    assert bill["output_tokens"] == 50
    assert bill["prompt_tokens"] == 1000
    assert result["tokens"]["total_tokens"] == 1050
    assert result["tokens"]["reasoning_tokens"] == 40
    sent = json.loads((tmp_path / "attempts.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert sent["deadline_seconds"] == 180.0
    sidecar = json.loads(
        (tmp_path / "model_outputs/deepseek-flash-thinking-on/U/multiple_0.json").read_text(encoding="utf-8")
    )
    assert sidecar["steps"][0]["reasoning_content"] == "because"
    assert (tmp_path / "result/deepseek-flash-thinking-on-U/non_live/BFCL_v4_multiple_result.json").is_file()


def test_send_refuses_a_body_whose_thinking_is_not_enabled(tmp_path, monkeypatch):
    from tool_compression.clean_start import runner

    case = {
        "id": "multiple_0",
        "category": "multiple",
        "question": [[{"role": "user", "content": "q"}]],
        "function": [],
    }

    def disabled(messages, tools, thinking):
        return request_body(messages, tools, "off")

    monkeypatch.setattr(runner, "request_body", disabled)
    script = _Deadlined({"choices": [{"message": {"role": "assistant", "content": "x"}}], "usage": _usage()})
    slots = [slot for slot in build_slots([case], ("on",)) if slot["arm"] == "U"]
    result = execute(
        [case], slots, tmp_path, script,
        ceiling_usd=Decimal("1"), thinking_modes=("on",), clock=_clock,
        policy=THINKING_ON_FULL_FLY_POLICY,
    )
    assert result["complete"] is False
    assert result["reason"] == "thinking_field_mismatch"
    assert script.bodies == []


def test_full_thinking_on_dry_plan_has_no_dollar_floor(tmp_path, monkeypatch):
    from tool_compression.clean_start.__main__ import main
    from tool_compression.clean_start.full import THINKING_ON_SLOT_SHA256

    _no_socket(monkeypatch)
    assert main(ON + ["--ceiling-usd", "1", "--out", str(tmp_path)]) == 0
    plan = json.loads((tmp_path / "run.json").read_text(encoding="utf-8"))
    assert plan["provider_contacted"] is False
    assert plan["official_settlement"] is False
    assert plan["full"] is True
    assert plan["thinking_on"] is True
    assert plan["ceiling_floor_applies"] is False
    assert "ceiling_floor_usd" not in plan
    assert plan["slots_total"] == 12952
    assert plan["thinking_modes_authorized"] == ["on"]
    assert plan["slot_sha256"] == THINKING_ON_SLOT_SHA256
    assert plan["read_timeout_seconds"] == [180.0, 300.0]
    assert plan["total_deadline_seconds"] == [180.0, 300.0]
    assert plan["retry_policy"]["name"] == "deadline-180s-retry-300s-skip"
    assert plan["retry_policy"]["after_last_failure"] == "skip_and_record"
    assert plan["ceiling_usd"] == "1"


def test_thinking_on_refuses_a_missing_ceiling_and_a_disabled_request(tmp_path, monkeypatch, capsys):
    from tool_compression.clean_start.__main__ import main
    from tool_compression.clean_start import runner

    _no_socket(monkeypatch)
    assert main(ON + ["--out", str(tmp_path / "none")]) == 2
    assert "no default" in capsys.readouterr().err
    assert not (tmp_path / "none").exists()

    def disabled(messages, tools, thinking):
        return {"model": "deepseek-v4-flash", "thinking": {"type": "disabled"}, "temperature": 0.001}

    monkeypatch.setattr(runner, "request_body", disabled)
    assert main(ON + ["--ceiling-usd", "1", "--out", str(tmp_path / "bad")]) == 2
    err = capsys.readouterr().err
    assert "thinking_not_enabled" in err
    assert "request_model" in err
    assert not (tmp_path / "bad").exists()


def test_live_thinking_on_fails_closed_without_a_key_or_during_peak(tmp_path, monkeypatch, capsys):
    import tool_compression.clean_start.__main__ as cli
    from tool_compression.clean_start import thinking_on

    _no_socket(monkeypatch)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setattr(thinking_on, "local_secrets_path", lambda: tmp_path / "absent-key")
    monkeypatch.setattr(cli, "_now", lambda: SATURDAY)
    code = cli.main(ON + [
        "--live", "--authorize-live", "--ceiling-usd", "1",
        "--bfcl-root", str(tmp_path / "no-gorilla"), "--out", str(tmp_path / "live"),
    ])
    assert code == 2
    err = capsys.readouterr().err
    assert "provider_key_missing" in err
    assert "studies/clean-start-usx/.secrets/deepseek_api_key" in err
    assert "offline_flag_required:HF_HUB_OFFLINE=1" in err
    assert "offline_flag_required:TRANSFORMERS_OFFLINE=1" in err
    assert "minilm_snapshot_missing" in err
    assert "bfcl_root_missing" in err
    assert not (tmp_path / "live" / "attempts.jsonl").exists()

    monkeypatch.setattr(cli, "_now", lambda: PEAK)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "local-test-key")
    assert cli.main(ON + [
        "--live", "--authorize-live", "--ceiling-usd", "1",
        "--bfcl-root", str(tmp_path / "no-gorilla"), "--out", str(tmp_path / "peak"),
    ]) == 2
    assert "off-peak" in capsys.readouterr().err
    assert "local-test-key" not in capsys.readouterr().err
    assert not (tmp_path / "peak").exists()


def test_live_key_file_is_not_printed(tmp_path, monkeypatch, capsys):
    import tool_compression.clean_start.__main__ as cli
    from tool_compression.clean_start import thinking_on

    secret = tmp_path / "deepseek_api_key"
    secret.write_text("DEEPSEEK_API_KEY=local-test-key\n", encoding="utf-8")
    monkeypatch.setattr(thinking_on, "local_secrets_path", lambda: secret)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setattr(cli, "_now", lambda: SATURDAY)
    monkeypatch.setattr(thinking_on, "thinking_on_live_gates", lambda *_args, **_kwargs: [])
    seen = {}

    def preflight(cases, slots, bfcl_root=None):
        seen["present"] = os.environ.get("DEEPSEEK_API_KEY") == "local-test-key"
        return ["stop-before-send"]

    monkeypatch.setattr(cli, "preflight", preflight)
    _no_socket(monkeypatch)
    try:
        code = cli.main(ON + [
            "--live", "--authorize-live", "--ceiling-usd", "3",
            "--bfcl-root", str(tmp_path / "gorilla"), "--out", str(tmp_path / "out"),
        ])
    finally:
        os.environ.pop("DEEPSEEK_API_KEY", None)
    assert code == 2
    assert seen.get("present") is True
    captured = capsys.readouterr()
    assert "local-test-key" not in captured.out
    assert "local-test-key" not in captured.err
    assert "stop-before-send" in captured.err
    assert not (tmp_path / "out" / "attempts.jsonl").exists()


def test_resume_and_continue_from_refuse_a_thinking_off_ledger(tmp_path, monkeypatch, capsys):
    from tool_compression.clean_start.__main__ import main

    _no_socket(monkeypatch)
    prior = tmp_path / "live-53204afc"
    prior.mkdir()
    payload = {
        "provider_contacted": True,
        "thinking_modes_authorized": ["off"],
        "official_settlement": False,
        "identity": {"retry_policy": "deadline-20s-retry-60s-skip"},
    }
    text = json.dumps(payload)
    (prior / "run.json").write_text(text, encoding="utf-8")
    (prior / "marker").write_text("keep", encoding="utf-8")
    new = tmp_path / "new-out"
    assert main(ON + ["--ceiling-usd", "1", "--resume", "--out", str(prior)]) == 2
    assert "thinking_on_refuses_thinking_off_ledger" in capsys.readouterr().err
    assert (prior / "run.json").read_text(encoding="utf-8") == text
    assert main(ON + [
        "--ceiling-usd", "1", "--continue-from", str(prior), "--out", str(new),
    ]) == 2
    err = capsys.readouterr().err
    assert "thinking_on_refuses_thinking_off_ledger" in err
    assert not new.exists()
    assert (prior / "marker").read_text(encoding="utf-8") == "keep"
    assert (prior / "run.json").read_text(encoding="utf-8") == text
