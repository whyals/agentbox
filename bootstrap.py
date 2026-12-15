import json
import os
import sys
import tempfile
from pathlib import Path

payload = json.load(sys.stdin)
script = Path.cwd() / "main.py"
with script.open("x", encoding="utf-8") as source:
    source.write(payload["code"])
with tempfile.TemporaryFile(dir=script.parent) as data:
    data.write(payload["stdin"].encode("utf-8"))
    data.seek(0)
    os.dup2(data.fileno(), 0)
os.execv(sys.executable, [sys.executable, "-I", "-B", str(script)])
