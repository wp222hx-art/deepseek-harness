#!/usr/bin/env python3
"""Start the console on an ephemeral port and check it serves what it claims.

This is deliberately an out-of-process check rather than a unit test of the
handler functions. The failure mode that matters here is "the page loads but
the API it calls is not there", and only a real socket catches that.

Offline by design: every endpoint exercised below is served from local data,
so this runs in CI without depending on Valve's uptime. The live Steam path is
covered separately by tests/test_live_steam.py.
"""

from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "toolkit" / "server.py"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def get(url: str) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def post(url: str, payload: dict) -> tuple[int, dict]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def main() -> int:
    port = free_port()
    proc = subprocess.Popen(
        [sys.executable, str(SERVER), "--port", str(port), "--host", "127.0.0.1"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    base = f"http://127.0.0.1:{port}"

    # Wait for the socket rather than sleeping a guessed interval.
    deadline = time.time() + 15
    while time.time() < deadline:
        if proc.poll() is not None:
            print("  FAIL  server exited during startup:")
            print((proc.stdout.read() if proc.stdout else "").rstrip())
            return 1
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.4):
                break
        except OSError:
            time.sleep(0.2)
    else:
        proc.kill()
        print("  FAIL  server did not open its port within 15s")
        return 1

    failed = 0

    def check(name: str, cond: bool, detail: str = "") -> None:
        nonlocal failed
        if cond:
            print(f"  ok    {name}")
        else:
            failed += 1
            print(f"  FAIL  {name}{': ' + detail if detail else ''}")

    try:
        # -- static --
        status, body = get(f"{base}/")
        check("GET / serves the console", status == 200 and b"gdx" in body, f"status={status}")
        for asset in ("style.css", "app.js", "favicon.svg", "selftest.html"):
            st, _ = get(f"{base}/{asset}")
            check(f"GET /{asset}", st == 200, f"status={st}")

        # -- health --
        status, body = get(f"{base}/api/health")
        health = json.loads(body)
        check("health reports ok", status == 200 and health["ok"] is True, body.decode()[:200])
        check("health lists commands", len(health["commands"]) >= 7)

        # -- roles --
        status, body = get(f"{base}/api/roles")
        roles = json.loads(body)["roles"]
        check("roles endpoint returns the full table", status == 200 and len(roles) == 11)
        check(
            "every role states a gap",
            all(len(r["gap"].strip()) > 30 for r in roles),
            str([r["role_id"] for r in roles if len(r["gap"].strip()) <= 30]),
        )
        check(
            "executable roles expose commands with params",
            all(
                r["commands"] and all(c["params"] for c in r["commands"])
                for r in roles
                if r["executable"]
            ),
        )

        # -- routing --
        status, data = post(f"{base}/api/route", {"question": "竞品的画风和配色对比"})
        ids = [c["route"]["role_id"] for c in data["candidates"]]
        check(
            "ambiguous question returns several candidates",
            status == 200 and len(ids) >= 2,
            str(ids),
        )
        _, data = post(f"{base}/api/route", {"question": "zzzz qqqq"})
        check("unmatched question returns none", data["candidates"] == [])

        # -- run: offline command, full envelope --
        status, data = post(
            f"{base}/api/run",
            {
                "command": "ua",
                "params": {"cpi": "0.9-1.6", "conversion_rate": "0.015-0.03", "arppu": "12-25"},
            },
        )
        check("ua runs", status == 200 and data["ok"] is True, json.dumps(data)[:200])
        check(
            "ua returns an interval, not a point estimate",
            "–" in data["result"]["payback_ratio"] or "-" in data["result"]["payback_ratio"],
            str(data["result"]),
        )

        # -- refusals --
        status, data = post(
            f"{base}/api/run",
            {"command": "summary", "params": {"appid": 620, "purchase_type": "all"}},
        )
        check(
            "missing include_offtopic is refused (no safe default)",
            status == 400 and data["kind"] == "bad_request",
            json.dumps(data)[:200],
        )
        status, data = post(f"{base}/api/run", {"command": "nope", "params": {}})
        check("unknown command is refused", status == 400)
        status, data = post(f"{base}/api/run", {"command": "compare", "params": {"appids": "620"}})
        check("comparable set of one is refused", status == 400)

        # -- traversal --
        status, _ = get(f"{base}/../server.py")
        check("path traversal is blocked", status in (403, 404), f"status={status}")

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

    print(f"\nserver check: {'PASS' if not failed else f'{failed} FAILED'}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
