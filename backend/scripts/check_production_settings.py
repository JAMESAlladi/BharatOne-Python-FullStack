"""Validate production settings without deploying."""

import os
import secrets
import subprocess
import sys
from pathlib import Path

backend = Path(__file__).resolve().parents[1]

environment = {
    **os.environ,
    "DEBUG": "False",
    "RAZORPAY_ENABLED": "False",
    "SECRET_KEY": secrets.token_urlsafe(64),
    "JWT_SIGNING_KEY": secrets.token_urlsafe(64),
    "ALLOWED_HOSTS": "api.example.invalid",
    "CORS_ALLOWED_ORIGINS": "https://app.example.invalid",
    "CSRF_TRUSTED_ORIGINS": "https://app.example.invalid",
    "DB_NAME": "bharatone_check",
    "DB_USER": "check_user",
    "DB_PASSWORD": secrets.token_urlsafe(32),
    "DB_HOST": "db.example.invalid",
    "DB_PORT": "5432",
    "DB_SSLROOTCERT": "/tmp/check-only-ca.pem",
    "REDIS_URL": "rediss://cache.example.invalid:6379/0",
}

subprocess.run(
    [
        sys.executable,
        "manage.py",
        "check",
        "--deploy",
        "--settings=config.production",
        "--fail-level",
        "ERROR",
    ],
    cwd=backend,
    env=environment,
    check=True,
)

print("Production configuration check passed.")

invalid_configurations = [
    ("SECRET_KEY", "weak-key"),
    ("JWT_SIGNING_KEY", "weak-key"),
    ("ALLOWED_HOSTS", "*"),
    ("CORS_ALLOWED_ORIGINS", "http://example.com"),
    ("CORS_ALLOWED_ORIGINS", ","),
    ("CSRF_TRUSTED_ORIGINS", "http://example.com"),
    ("REDIS_URL", "redis://localhost:6379/0"),
]

for name, value in invalid_configurations:
    invalid_environment = {
        **environment,
        name: value,
    }

    result = subprocess.run(
        [
            sys.executable,
            "manage.py",
            "check",
            "--settings=config.production",
        ],
        cwd=backend,
        env=invalid_environment,
        capture_output=True,
        text=True,
    )

    if (
        result.returncode == 0
        or "ImproperlyConfigured" not in result.stderr
    ):
        raise RuntimeError(
            f"Invalid configuration was not safely rejected: {name}"
        )

    print(f"PASS: Invalid {name} rejected.")

print("All seven configuration rejection tests passed.")
