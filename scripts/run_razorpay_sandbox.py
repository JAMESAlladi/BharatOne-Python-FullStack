"""Run Django commands with temporary Razorpay test credentials."""

import os
import re
import secrets
import subprocess
import sys
from getpass import getpass
from pathlib import Path

root = Path(__file__).resolve().parents[1]

if len(sys.argv) < 2:
    raise SystemExit("A Django management command is required.")

key_id = getpass("Enter Razorpay TEST Key ID: ").strip()
key_secret = getpass("Enter Razorpay TEST Key Secret: ").strip()

if not re.fullmatch(r"rzp_test_[A-Za-z0-9]+", key_id):
    raise SystemExit("Only test credentials are permitted.")

if not key_secret:
    raise SystemExit("Key Secret is required.")

environment = {
    **os.environ,
    "RAZORPAY_KEY_ID": key_id,
    "RAZORPAY_KEY_SECRET": key_secret,
    "RAZORPAY_WEBHOOK_SECRET": secrets.token_urlsafe(32),
}

command = [
    "docker", "compose",
    "--env-file", ".env.docker.dev",
    "-f", "compose.dev.yaml",
    "run", "--rm", "--no-deps", "-T",
    "-e", "RAZORPAY_ENABLED=True",
    "-e", "RAZORPAY_SANDBOX_CHECKOUT_ENABLED=True",
    "-e", "RAZORPAY_KEY_ID",
    "-e", "RAZORPAY_KEY_SECRET",
    "-e", "RAZORPAY_WEBHOOK_SECRET",
    "backend",
    "python", "manage.py",
    *sys.argv[1:],
]

result = subprocess.run(
    command,
    cwd=root,
    env=environment,
)

raise SystemExit(result.returncode)
