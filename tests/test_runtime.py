import json
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from src.api import app
from src.runner import IMAGE


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("API_KEY", "local-test")
    monkeypatch.setenv("AUDIT_FILE", str(tmp_path / "audit.jsonl"))
    with TestClient(app, headers={"X-API-Key": "local-test"}) as session:
        yield session


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=5).strip()


def active():
    return docker(
        "ps", "-aq", "--filter", "label=agentbox.role=runner", "--filter", f"ancestor={IMAGE}"
    ).splitlines()


def execute(client, code, profile="standard"):
    return client.post("/v1/execute", json={"profile": profile, "code": code})


@pytest.mark.parametrize("profile,mb", [("strict", 128), ("standard", 256)])
def test_running_container(client, profile, mb, tmp_path):
    previous = set(active())
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(client_run, profile)
        until = time.monotonic() + 2.5
        while not (ids := set(active()) - previous):
            assert time.monotonic() < until, "Runner did not start"
            time.sleep(0.04)
        (name,) = ids
        data = json.loads(docker("inspect", name))[0]
        config = data["HostConfig"]
        assert config["Memory"] == config["MemorySwap"] == mb * 1_000_000
        assert config["NanoCpus"] == 500_000_000
        assert config["PidsLimit"] == 16
        assert config["ReadonlyRootfs"] and config["NetworkMode"] == "none"
        assert not config["Binds"] and not any(m["Type"] == "bind" for m in data["Mounts"])
        assert data["Config"]["User"] == "65534:65534"
        assert execute(client, "print(2)").status_code == 429
        assert set(active()) - previous == {name}
        result = future.result(timeout=12)
    assert result.status_code == 200 and result.json()["status"] == "ok"
    assert name not in active()
    records = (tmp_path / "audit.jsonl").read_text().splitlines()
    assert [json.loads(row)["id"] for row in records] == [result.json()["id"]]


def client_run(profile):
    with TestClient(app, headers={"X-API-Key": "local-test"}) as session:
        return execute(session, "import time; time.sleep(1.5)", profile)


def test_memory_limit_and_recovery(client):
    for code in (124, 137):
        assert execute(client, f"raise SystemExit({code})").json()["status"] == "error"
    previous = set(active())
    result = execute(client, "buf = bytearray(160_000_000)", "strict")
    assert result.status_code == 200
    assert result.json()["status"] == "memory_limit"
    assert result.json()["output"] == ""
    assert not set(active()) - previous
    assert execute(client, "print(0)").json()["output"] == "0\n"


def test_unavailable_socket(client, tmp_path, monkeypatch):
    monkeypatch.delenv("DOCKER_CONTEXT", raising=False)
    monkeypatch.setenv("DOCKER_HOST", f"unix://{tmp_path}/absent.sock")
    assert client.get("/health").status_code == 503
