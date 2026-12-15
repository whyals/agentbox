import os
from unittest.mock import Mock
from uuid import uuid4

import pytest

from src.domain import PROFILES, Result, TimeoutExceeded
from src.runner import oom_killed
from src.service import record


@pytest.mark.parametrize("profile,maximum", [("strict", 3), ("standard", 10)])
def test_timeout_boundaries(profile, maximum):
    limits = PROFILES[profile]
    assert limits.with_timeout(None).seconds == maximum
    assert limits.with_timeout(1).seconds == 1
    assert limits.with_timeout(maximum).seconds == maximum
    for seconds in (0, maximum + 1):
        with pytest.raises(TimeoutExceeded):
            limits.with_timeout(seconds)


def test_short_timeout_preserves_other_limits():
    limits = PROFILES["standard"].model_copy(update={"output_bytes": 512})
    changed = limits.with_timeout(2)
    assert changed.model_dump() == {**limits.model_dump(), "seconds": 2}
    assert limits.seconds == 10


def test_partial_write_keeps_previous_records(tmp_path, monkeypatch):
    path = tmp_path / "audit.jsonl"
    result = Result(id=uuid4(), profile="strict", status="ok", duration_ms=1, output="0")
    record(result, path)
    original = path.read_bytes()
    write = os.write

    def short_write(fd, data):
        return write(fd, data[:10])

    with monkeypatch.context() as patch:
        patch.setattr(os, "write", short_write)
        with pytest.raises(OSError):
            record(result, path)
    assert path.read_bytes() == original


def test_delayed_oom_confirmation(monkeypatch):
    inspect = Mock(side_effect=[Mock(stdout=b"false"), Mock(stdout=b"true")])
    monkeypatch.setattr("src.runner.subprocess.run", inspect)
    monkeypatch.setattr("src.runner.time.sleep", Mock())
    assert oom_killed("example", 137)
    assert inspect.call_count == 2


def test_exit_code_alone_is_not_oom(monkeypatch):
    inspect = Mock(return_value=Mock(stdout=b"false"))
    monkeypatch.setattr("src.runner.subprocess.run", inspect)
    monkeypatch.setattr("src.runner.time.sleep", Mock())
    assert not oom_killed("example", 137)
