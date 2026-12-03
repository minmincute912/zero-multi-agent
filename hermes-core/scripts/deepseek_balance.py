#!/usr/bin/env python3
"""Daily DeepSeek prepaid-balance report, no LLM. Always prints (so a missing message means the job broke).

Used with `hermes cron create ... --no-agent --script deepseek_balance.py`. Reads DEEPSEEK_API_KEY from the
environment or the platform .env. Keeps the last balance in ~/.hermes/deepseek_balance.json to show spend since.
"""
import json
import os
import urllib.request
from pathlib import Path

LOW = float(os.environ.get("DEEPSEEK_LOW_USD", "3"))  # warn below this
STATE = Path.home() / ".hermes" / "deepseek_balance.json"


def key():
    if os.environ.get("DEEPSEEK_API_KEY"):
        return os.environ["DEEPSEEK_API_KEY"]
    for env in (Path("/opt/hermes-platform/.env"), Path.home() / ".hermes" / ".env"):
        if env.is_file():
            for line in env.read_text().splitlines():
                if line.startswith("DEEPSEEK_API_KEY="):
                    return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("DeepSeek balance: DEEPSEEK_API_KEY not found")


try:
    req = urllib.request.Request("https://api.deepseek.com/user/balance", headers={"Authorization": f"Bearer {key()}"})
    with urllib.request.urlopen(req, timeout=20) as r:
        info = next(b for b in json.load(r)["balance_infos"] if b["currency"] == "USD")
    bal = float(info["total_balance"])
except Exception as e:
    raise SystemExit(f"DeepSeek balance check failed: {type(e).__name__}: {e}")

prev = None
try:
    prev = json.loads(STATE.read_text())["balance"]
except (OSError, ValueError, KeyError):
    pass
STATE.write_text(json.dumps({"balance": bal}))

line = f"DeepSeek balance: ${bal:.2f}"
if prev is not None:
    line += f" (since last check: {bal - prev:+.2f})"
    if bal < prev and bal / (prev - bal) < 14:  # fewer than ~14 days left at yesterday's burn rate
        line += f"; about {bal / (prev - bal):.0f} days left at that rate"
if bal < LOW:
    line = "LOW " + line + f", below ${LOW:g}. Top up at platform.deepseek.com."
print(line)
