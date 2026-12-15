import json
import os
import selectors
import subprocess
import tempfile
import time
from uuid import uuid4

from src.domain import Limits, Status

IMAGE = os.getenv("RUNNER_IMAGE", "agentbox-runner:0.4.0")


def collect(proc: subprocess.Popen[bytes], deadline: float, limit: int) -> tuple[Status, str]:
    assert proc.stdout
    buf = bytearray()
    with selectors.DefaultSelector() as sel:
        sel.register(proc.stdout, selectors.EVENT_READ)
        while True:
            left = deadline - time.monotonic()
            if left <= 0 or not sel.select(left):
                return "timeout", ""
            chunk = os.read(proc.stdout.fileno(), 4096)
            if not chunk:
                break
            buf.extend(chunk)
            if len(buf) > limit:
                return "output_limit", ""
    rc = proc.wait(timeout=max(0, deadline - time.monotonic()))
    if rc == 125 and not buf:
        return "infra_error", ""
    return ("ok" if rc == 0 else "error"), buf.decode("utf8", "replace").replace("\x00", "�")


def oom_killed(name: str, returncode: int | None) -> bool:
    for delay in (0, 0.05, 0.15, 0.3) if returncode == 137 else (0,):
        if delay:
            time.sleep(delay)
        state = subprocess.run(
            ["docker", "inspect", "--format", "{{.State.OOMKilled}}", name],
            check=True,
            capture_output=True,
            timeout=3,
        )
        if state.stdout.strip() == b"true":
            return True
    return False


def execute(code: str, limits: Limits, stdin: str) -> tuple[Status, str]:
    name = "agentbox-" + uuid4().hex
    cmd = [
        "docker",
        "run",
        "--name",
        name,
        "--pull=never",
        "--label=agentbox.role=runner",
        "--network=none",
        f"--memory={limits.memory_mb * 1000000}",
        f"--memory-swap={limits.memory_mb * 1000000}",
        f"--cpus={limits.cpus}",
        f"--pids-limit={limits.processes}",
        "--user=65534:65534",
        "--read-only",
        "--tmpfs=/tmp:rw,noexec,nosuid,size=16m",
        "--workdir=/tmp",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--log-driver=none",
        "-i",
        IMAGE,
    ]
    with tempfile.TemporaryFile() as inp:
        inp.write(json.dumps({"code": code, "stdin": stdin}).encode())
        inp.seek(0)
        deadline = time.monotonic() + limits.seconds
        with subprocess.Popen(
            cmd, stdin=inp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        ) as proc:
            try:
                status, output = collect(proc, deadline, limits.output_bytes)
                if status == "error" and (
                    proc.returncode == 124 or oom_killed(name, proc.returncode)
                ):
                    return "memory_limit", ""
                return status, output
            except subprocess.TimeoutExpired:
                return "timeout", ""
            finally:
                if proc.poll() is None:
                    proc.kill()
                subprocess.run(
                    ["docker", "rm", "-f", name], timeout=5, check=True, capture_output=True
                )
