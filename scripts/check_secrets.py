"""Check Git-tracked paths and contents, and local client bundles, without printing secrets."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERN = re.compile(
    rb"(?:-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[0-9A-Za-z]{36,}|(?:PK_|AK_)[0-9A-Za-z]{30}\b)"
)
paths = (
    subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
)
secrets = set()
for p in (ROOT / "backend/.env", ROOT / "backend/.env.private"):
    if p.exists():
        for line in p.read_text(encoding="utf-8-sig").splitlines():
            key, _, value = line.partition("=")
            if key.strip() in {
                "POSTGRES_PASSWORD",
                "PYPSX_API_KEY_ID",
                "PYPSX_API_SECRET_KEY",
            }:
                value = value.strip().strip("\x22'")
                if len(value) >= 8:
                    secrets.add(value.encode())
bad = []
files = [ROOT / p for p in paths if p]
files.extend((ROOT / "frontend/.next/static").rglob("*.js"))
for p in files:
    if not p.is_file():
        continue
    data = p.read_bytes()
    if (
        (p.name.startswith(".env") and not p.name.endswith(".example"))
        or ".local" in p.relative_to(ROOT).parts
        or PATTERN.search(data)
        or any(v in data for v in secrets)
    ):
        bad.append(p.relative_to(ROOT))
if bad:
    raise SystemExit("Review possible private material in: " + ", ".join(map(str, bad)))
print("Tracked files and available client bundles passed secret checks.")
