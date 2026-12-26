"""Run both processes on one temporary Render instance. No always-on scheduling."""

import os
import signal
import subprocess
import sys
import threading
from collections.abc import Mapping


def service_environment(source: Mapping[str, str]) -> dict[str, str]:
    env = dict(source)
    if not env.get("APP_ORIGIN"):
        origin = env["RENDER_EXTERNAL_URL"].rstrip("/")
        if not origin.startswith("https://") or not origin.endswith(".onrender.com"):
            raise ValueError("Expected a Render HTTPS origin")
        env["APP_ORIGIN"] = origin
    env.update(PRODUCTION="true", DATABASE_NOTES="true", SANDBOX_ENABLED="false")
    return env


def main() -> int:
    env = service_environment(os.environ)
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    web = [
        "uvicorn",
        "commander.api:create_app",
        "--factory",
        "--host",
        "0.0.0.0",
        "--port",
        env.get("PORT", "10000"),
        "--no-access-log",
    ]
    children: list[subprocess.Popen[bytes]] = []
    try:
        # Both entry points migrate under the same PostgreSQL advisory lock.
        for args in (web, ["commander.worker"]):
            children.append(subprocess.Popen([sys.executable, "-m", *args], env=env))
        while not stop.wait(1):
            if any(child.poll() is not None for child in children):
                return 1
        return 0
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    raise SystemExit(main())
