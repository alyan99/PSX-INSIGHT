"""Fetch the OGDC quote for private display. No intraday data is persisted."""

import json
import math
import os
import subprocess
import sys
from datetime import UTC, datetime

from app.database import Settings


def quote():
    settings = Settings()
    if settings.data_mode != "private":
        raise ValueError("Private mode required")
    env = os.environ.copy()
    for key in ("pypsx_api_key_id", "pypsx_api_secret_key"):
        env[key.upper()] = getattr(settings, key).get_secret_value()
    proc = subprocess.run(
        [sys.executable, "-m", "app.private_quote"],
        env=env,
        capture_output=True,
        timeout=12,
        check=True,
    )
    return json.loads(proc.stdout)


if __name__ == "__main__":
    from contextlib import redirect_stdout

    import pypsx

    with redirect_stdout(sys.stderr):
        data = pypsx.get_quote("OGDC")
    price = float(data["price"])
    if data["symbol"] != "OGDC" or not math.isfinite(price) or price <= 0:
        raise ValueError("Invalid quote")
    print(
        json.dumps(
            dict(
                symbol="OGDC",
                price=price,
                market_state=data["market_state"],
                timestamp=datetime.fromtimestamp(data["timestamp_ms"] / 1000, UTC).isoformat(),
            )
        )
    )
