import json
import os
import subprocess
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4

from src.domain import PROFILES, Limits, Result, Script, Status

slot = Lock()


class Busy(Exception):
    pass


def record(result: Result, path: Path) -> None:
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "id": str(result.id),
        "profile": result.profile,
        "status": result.status,
        "duration_ms": result.duration_ms,
    }
    data = (json.dumps(event) + "\n").encode()
    with path.open("ab", buffering=0) as stream:
        fd = stream.fileno()
        size = os.fstat(fd).st_size
        try:
            if os.write(fd, data) != len(data):
                raise OSError("Incomplete audit record")
            os.fsync(fd)
        except OSError:
            os.ftruncate(fd, size)
            raise


def run(
    script: Script, path: Path, execute: Callable[[str, Limits, str], tuple[Status, str]]
) -> Result:
    limits = PROFILES[script.profile].with_timeout(script.timeout_s)
    if not slot.acquire(False):
        raise Busy
    try:
        start = time.monotonic()
        try:
            status, output = execute(script.code, limits, script.stdin)
        except (OSError, subprocess.SubprocessError):
            status, output = "infra_error", ""
        result = Result(
            id=uuid4(),
            profile=script.profile,
            status=status,
            duration_ms=int(1000 * (time.monotonic() - start)),
            output=output,
        )
        record(result, path)
        return result
    finally:
        slot.release()
