import io
import json
import os
import runpy
import sys
from pathlib import Path


def test_bootstrap(monkeypatch, tmp_path):
    bootstrap = Path(__file__).resolve().parents[1] / "bootstrap.py"
    payload = {"code": "print(input())", "stdin": "тест\n"}
    calls = []

    def redirect(fd, target):
        assert target == 0
        assert os.read(fd, 100) == payload["stdin"].encode()

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    with monkeypatch.context() as patch:
        patch.setattr(os, "dup2", redirect)
        patch.setattr(os, "execv", lambda exe, args: calls.append((exe, args)))
        runpy.run_path(str(bootstrap))
    script = tmp_path / "main.py"
    assert script.read_text() == payload["code"]
    assert calls == [(sys.executable, [sys.executable, "-I", "-B", str(script)])]
