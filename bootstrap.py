import json
import os
import sys
from pathlib import Path

payload = json.load(sys.stdin)
Path("/tmp/main.py").write_text(payload["code"], encoding="utf-8")
with open("/tmp/input.txt", "w+b") as data:
    data.write(payload["stdin"].encode("utf-8"))
    data.seek(0)
    os.dup2(data.fileno(), 0)
os.execv(sys.executable, [sys.executable, "-I", "-B", "/tmp/main.py"])
