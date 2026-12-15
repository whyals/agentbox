import json

import pytest
from fastapi.testclient import TestClient

from src.api import app
from src.service import slot

client = TestClient(app, headers={"X-API-Key": "test-only"})
route = "/v1/execute"


@pytest.fixture(autouse=True)
def audit(monkeypatch, tmp_path):
    p = tmp_path / "audit.jsonl"
    monkeypatch.setenv("API_KEY", "test-only")
    monkeypatch.setenv("AUDIT_FILE", str(p))
    return p


def send(code, profile="strict"):
    r = client.post(route, json={"code": code, "profile": profile})
    assert r.status_code == 200
    return r.json()


def test_profiles():
    assert client.get("/health").status_code == 200
    p = client.get("/v1/profiles").json()
    assert p["standard"]["memory_mb"] == 256 and p["strict"]["seconds"] == 3


def test_auth(audit):
    assert (
        client.post(route, json={"code": "pass"}, headers={"X-API-Key": "wrong"}).status_code
        == 401
    )
    assert not audit.exists()


def test_validation(audit):
    for body in [
        {"code": ""},
        {"code": " "},
        {"code": "a" * 65537},
        {"code": "pass", "profile": "other"},
        {"code": "pass", "network": True},
    ]:
        assert client.post(route, json=body).status_code == 422
    assert not audit.exists()


def test_busy():
    with slot:
        assert client.post(route, json={"code": "pass"}).status_code == 429


def test_audit(audit):
    a = send("print(6*7)")
    b = send("print(1/0)", "standard")
    assert a["status"] == "ok" and a["output"] == "42\n"
    assert b["status"] == "error" and "ZeroDivisionError" in b["output"]
    rows = [json.loads(s) for s in audit.read_text().splitlines()]
    assert [r["id"] for r in rows] == [a["id"], b["id"]]
    for row in rows:
        assert set(row) == {"timestamp", "id", "duration_ms", "profile", "status"}


def test_timeout():
    assert send("import time; time.sleep(6)")["status"] == "timeout"


def test_output():
    for n, status in [(16384, "ok"), (16385, "output_limit")]:
        r = send(f"print('x'*{n},end='')")
        assert r["status"] == status
        assert r["output"] == ("x" * n if status == "ok" else "")


def test_isolation():
    assert send("open('/tmp/item','w').close()")["status"] == "ok"
    assert send("import os; print(os.path.exists('/tmp/item'))")["output"] == "False\n"


@pytest.mark.parametrize("profile", ["strict", "standard"])
def test_environment(profile):
    code = """import errno, os, socket
from pathlib import Path
print(os.getuid())
interfaces = Path('/sys/class/net')
print(sorted(p.name for p in interfaces.iterdir() if int((p/'flags').read_text(), 16) & 1))
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
    try:
        sock.connect(('192.0.2.1', 9))
    except OSError as exc:
        print(exc.errno == errno.ENETUNREACH)
    else:
        print(False)
print(next(s.split()[1] for s in open('/proc/self/status') if s.startswith('Seccomp:')))
print(os.statvfs('/').f_flag & os.ST_RDONLY)"""
    result = send(code, profile)
    assert result["status"] == "ok"
    assert result["output"].splitlines() == ["65534", "['lo']", "True", "2", "1"]


def test_runtime_failure(monkeypatch):
    def fail(*args):
        raise OSError

    monkeypatch.setattr("src.api.execute", fail)
    assert send("pass")["status"] == "infra_error"


def test_log_failure(monkeypatch, tmp_path):
    monkeypatch.setenv("AUDIT_FILE", str(tmp_path))
    monkeypatch.setattr("src.api.execute", lambda *_: ("ok", ""))
    assert client.post(route, json={"code": "pass"}).status_code == 503


def test_timeout_policy(audit):
    for opt in [
        {"timeout_s": 0},
        {"timeout_s": 11},
        {"profile": "strict", "timeout_s": 4},
        {"timeout_s": True},
        {"stdin": "x" * 262145},
    ]:
        assert client.post(route, json={"code": "pass", **opt}).status_code == 422
    assert not audit.exists()
    assert (
        client.post(route, json={"code": "import time; time.sleep(4)", "timeout_s": 1}).json()[
            "status"
        ]
        == "timeout"
    )


def test_large_source():
    result = client.post(
        route, json={"code": "#" + "x" * 20000 + "\nprint(__file__)", "timeout_s": 10}
    ).json()
    assert result["output"] == "/tmp/main.py\n"


def test_key_matrix(audit):
    for headers in ({}, {"X-API-Key": "bad"}):
        anonymous = TestClient(app, headers=headers)
        assert anonymous.get("/v1/profiles").status_code == 401
        assert anonymous.post(route, json={"code": "pass"}).status_code == 401
    assert not audit.exists()


def test_health_down(monkeypatch):
    def offline(*args, **kwargs):
        raise OSError

    monkeypatch.setattr("src.api.subprocess.run", offline)
    assert client.get("/health").status_code == 503


def test_contract():
    from pathlib import Path

    assert app.openapi() == json.loads(Path("api/openapi.json").read_text())


def test_limits():
    profiles = client.get("/v1/profiles").json()
    for profile, seconds, mb in [("strict", 3, 128), ("standard", 10, 256)]:
        assert profiles[profile] == dict(
            seconds=seconds,
            max_seconds=seconds,
            memory_mb=mb,
            cpus=0.5,
            processes=16,
            output_bytes=16384,
        )


def test_repeat_after_timeout(audit):
    source = "n = 3\nwhile n > 0:\n    n - 1\nprint(n)"
    a = send(source)
    b = send(source.replace("n - 1", "n -= 1"))
    assert (a["status"], a["output"]) == ("timeout", "")
    assert (b["status"], b["output"]) == ("ok", "0\n")
    assert a["id"] != b["id"]
    assert [json.loads(row)["id"] for row in audit.read_text().splitlines()] == [a["id"], b["id"]]


def test_auth_precedes_body_validation(audit):
    for body in (b"{}", b"{", b'{"code":""}'):
        for key, expected in [(None, 401), ("wrong", 401), ("test-only", 422)]:
            headers = {"Content-Type": "application/json"}
            if key is not None:
                headers["X-API-Key"] = key
            response = TestClient(app).post(route, content=body, headers=headers)
            assert response.status_code == expected
    assert not audit.exists()
