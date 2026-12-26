"""Exercise the verification script without installing software or starting services."""

import os
import subprocess
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    "failure",
    ["", "app", "memory-sync", "memory-path", "memory", "frontend", "secrets", "app,memory"],
)
def test_release_audits_run_independently_and_block_on_any_failure(tmp_path, failure):
    script = Path(__file__).resolve().parents[1] / "scripts/verify.sh"
    # Stub commands in an isolated checkout. An early failure must not hide other findings.
    (tmp_path / "scripts").mkdir()
    target = tmp_path / "scripts/verify.sh"
    target.write_bytes(script.read_bytes())
    memory_bin = tmp_path / "memory_service/.venv/bin"
    memory_bin.mkdir(parents=True)
    for executable in (tmp_path / "uv", tmp_path / "npm", memory_bin / "python"):
        executable.write_text(
            """#!/usr/bin/env bash
case "$*" in
  "run pip-audit --local "*) check=app ;;
  "sync --project memory_service "*) check=memory-sync ;;
  "-c "*"purelib"*) check=memory-path; echo /test-packages ;;
  "run pip-audit --path /test-packages "*) check=memory ;;
  "--prefix frontend audit "*) check=frontend ;;
  "run python scripts/scan_secrets.py") check=secrets ;;
  *) exit 0 ;;
esac
echo "$check" >> checks
[[ ",$FAIL," != *",$check,"* ]]
"""
        )
        executable.chmod(0o755)
    result = subprocess.run(
        ["bash", str(target)],
        cwd=tmp_path,
        env={"PATH": f"{tmp_path}:{os.environ['PATH']}", "FAIL": failure},
        capture_output=True,
        text=True,
        timeout=10,
    )
    calls = (tmp_path / "checks").read_text().splitlines()
    assert (result.returncode != 0) == bool(failure)
    expected = ["app", "memory-sync", "frontend", "secrets"]
    if failure != "memory-sync":
        expected.append("memory-path")
    if failure not in {"memory-sync", "memory-path"}:
        expected.append("memory")
    assert sorted(calls) == sorted(expected)
