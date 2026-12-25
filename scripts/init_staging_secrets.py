import os
import secrets
from pathlib import Path

path = Path(__file__).resolve().parents[1] / ".env.staging"

if path.exists():
    print("Existing staging credentials preserved.")
else:
    values = {
        "BHARATONE_STAGING_SECRET_KEY": secrets.token_urlsafe(64),
        "BHARATONE_STAGING_JWT_KEY": secrets.token_urlsafe(64),
        "BHARATONE_STAGING_DB_PASSWORD": secrets.token_hex(32),
        "BHARATONE_STAGING_APP_DB_PASSWORD": secrets.token_hex(32),
        "BHARATONE_STAGING_REDIS_PASSWORD": secrets.token_hex(32),
    }

    fd = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600,
    )

    with os.fdopen(fd, "w") as file:
        for key, value in values.items():
            file.write(f"{key}={value}\n")

    print("Staging credentials generated successfully.")
