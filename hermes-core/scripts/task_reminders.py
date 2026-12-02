#!/usr/bin/env python3
"""Zero-LLM reminders: list open vault tasks that are overdue, due today or due tomorrow.

Prints nothing when there is nothing to report, so the cron job stays silent.
Task format (Obsidian Tasks): `- [ ] text 📅 YYYY-MM-DD`. Set VAULT_DIR to override the vault path.
"""
import datetime as dt
import os
import re
from pathlib import Path
from zoneinfo import ZoneInfo

VAULT = Path(os.environ.get("VAULT_DIR", "/srv/hermes/workspace/vault"))
FILES = ("Tasks.md", "Inbox.md")
TASK = re.compile(r"^\s*- \[ \] (.+?)\s*$")
DUE = re.compile(r"\s*📅\s*(\d{4}-\d{2}-\d{2})")

today = dt.datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()
tomorrow = today + dt.timedelta(days=1)
buckets = {"Overdue": [], "Due today": [], "Due tomorrow": []}

for name in FILES:
    path = VAULT / name
    if not path.is_file():
        continue
    for line in path.read_text(encoding="utf-8").splitlines():
        m = TASK.match(line)
        d = m and DUE.search(m.group(1))
        if not d:
            continue
        try:
            due = dt.date.fromisoformat(d.group(1))
        except ValueError:
            continue
        text = DUE.sub("", m.group(1)).strip()
        if due < today:
            buckets["Overdue"].append(f"- {text} (was due {due})")
        elif due == today:
            buckets["Due today"].append(f"- {text}")
        elif due == tomorrow:
            buckets["Due tomorrow"].append(f"- {text}")

if any(buckets.values()):
    print(f"Task reminders for {today}")
    for title, items in buckets.items():
        if items:
            print(f"\n{title}:")
            print("\n".join(items))
