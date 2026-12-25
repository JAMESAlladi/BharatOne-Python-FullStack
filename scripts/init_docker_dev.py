"""Generate private credentials for local Docker development."""

import os
import secrets
from pathlib import Path

path = Path(__file__).resolve().parents[1] / ".env.docker.dev"

if path.exists():
    print("Existing Docker credentials preserved.")
else:
    values = {
        "BHARATONE_DEV_SECRET_KEY": secrets.token_urlsafe(64),
        "BHARATONE_DEV_JWT_KEY": secrets.token_urlsafe(64),
        "BHARATONE_DEV_DB_PASSWORD": secrets.token_urlsafe(32),
    }

    fd = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600,
    )

    with os.fdopen(fd, "w") as file:
        for key, value in values.items():
            file.write(f"{key}={value}\n")

    print("Docker development credentials generated.")
