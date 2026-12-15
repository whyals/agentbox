import json
import os
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

base = "http://127.0.0.1:" + os.getenv("API_PORT", "18084")
compose = ["docker-compose"] if shutil.which("docker-compose") else ["docker", "compose"]


def run(*args):
    return subprocess.check_output([*compose, *args], timeout=100)


def journal():
    return run("exec", "-T", "api", "cat", "/data/audit.jsonl")


def request(path, body=None, expected=200, key=None):
    req = Request(
        base + path,
        data=None if body is None else json.dumps(body).encode(),
        headers={"X-API-Key": key or os.environ["API_KEY"], "Content-Type": "application/json"},
    )
    try:
        with urlopen(req, timeout=20) as res:
            status, data = res.status, json.load(res)
    except HTTPError as exc:
        status, data = exc.code, json.load(exc)
    assert status == expected, (path, status, data)
    return data


def execute(code, profile="standard", expected=200):
    return request("/v1/execute", {"code": code, "profile": profile}, expected)


def check_journal(results, before):
    saved = journal()
    assert saved.startswith(before)
    rows = [json.loads(row) for row in saved[len(before) :].splitlines()]
    fields = {"id", "status", "profile", "duration_ms"}
    assert len({r["id"] for r in results}) == len(results)
    for result, row in zip(results, rows, strict=True):
        assert set(row) == fields | {"timestamp"}
        assert all(result[k] == row[k] for k in fields)
    run("restart", "api")
    run("up", "-d", "--no-build", "--wait", "api")
    assert saved == journal()
    return rows


def main():
    assert request("/health") == {"status": "ok"}
    profiles = request("/v1/profiles")
    assert {k: v["seconds"] for k, v in profiles.items()} == {"strict": 3, "standard": 10}
    request("/v1/profiles", expected=401, key="invalid")
    print("AT-001 profiles, 401 OK")
    warm = execute("print(0)")
    assert (warm["status"], warm["output"]) == ("ok", "0\n")
    before = journal()
    source = "n = 3\nwhile n > 0:\n    n - 1\nprint(n)"
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(execute, source, "strict")
        time.sleep(0.6)
        execute("print(2)", expected=429)
        timeout = first.result()
    assert (timeout["status"], timeout["output"]) == ("timeout", "")
    print("AT-002 timeout, 429 OK")
    fixed = execute(source.replace("n - 1", "n -= 1"), "strict")
    assert (fixed["status"], fixed["output"]) == ("ok", "0\n")
    error = execute("1/0")
    assert error["status"] == "error" and "ZeroDivisionError" in error["output"]
    execute("", expected=422)
    print("AT-003 ok, error, 422 OK")
    rows = check_journal([timeout, fixed, error], before)
    print("AT-004 three records, restart OK")
    durations = []
    for _ in range(21):
        start = time.monotonic()
        result = execute("print(0)")
        durations.append(round((time.monotonic() - start) * 1000, 2))
        assert result["status"] == "ok" and result["output"] == "0\n"
    sample = durations[1:]
    passed = sum(ms <= 5000 for ms in sample)
    print(f"NFR-010 {passed}/20, p95 {sorted(sample)[18]} ms")
    report = {
        "commit": os.getenv("GITHUB_SHA", "local"),
        "records": rows,
        "warmup_ms": durations[0],
        "response_ms": sample,
        "within_5s": passed,
        "p95_ms": sorted(sample)[18],
    }
    Path("acceptance.json").write_text(json.dumps(report, indent=2) + "\n")
    assert passed >= 19


if __name__ == "__main__":
    main()
