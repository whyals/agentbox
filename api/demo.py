import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

base = "http://127.0.0.1:" + os.getenv("API_PORT", "18084")
key = os.getenv("API_KEY", "")
if not key and Path(".env").exists():
    key = next(
        (s[8:] for s in Path(".env").read_text().splitlines() if s.startswith("API_KEY=")), ""
    )
if not key:
    raise SystemExit("Set API_KEY in .env or environment")


def call(path, body=None, expected=200):
    req = Request(
        base + path,
        data=None if body is None else json.dumps(body).encode(),
        headers={"X-API-Key": key, "Content-Type": "application/json"},
    )
    try:
        with urlopen(req, timeout=20) as res:
            status, data = res.status, json.load(res)
    except HTTPError as exc:
        status, data = exc.code, json.load(exc)
    print(path, status, json.dumps(data, ensure_ascii=False))
    if status != expected:
        raise SystemExit(f"Expected HTTP {expected}")
    return data


call("/health")
call("/v1/profiles")
source = "n = 3\nwhile n > 0:\n    n - 1\nprint(n)"
ids = set()
for code, profile, status in [
    (source, "strict", "timeout"),
    (source.replace("n - 1", "n -= 1"), "strict", "ok"),
    ("1/0", "standard", "error"),
]:
    result = call("/v1/execute", {"profile": profile, "code": code})
    assert result["status"] == status
    assert result["id"] not in ids
    ids.add(result["id"])
    if status == "ok":
        assert result["output"] == "0\n"
    if status == "error":
        assert "ZeroDivisionError" in result["output"]
call("/v1/execute", {"code": "pass", "profile": "strict", "timeout_s": 4}, 422)
