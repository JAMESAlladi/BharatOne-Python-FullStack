import ssl
import time
import argparse
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import (
    build_opener,
    HTTPSHandler,
    ProxyHandler,
    HTTPRedirectHandler,
)

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "https://localhost:8443"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


context = ssl.create_default_context(
    cafile=str(ROOT / "secrets/staging/ca.pem")
)

opener = build_opener(
    ProxyHandler({}),
    HTTPSHandler(context=context),
    NoRedirect(),
)

CHECKS = {
    "Frontend": "/frontend-health/",
    "Backend": "/api/health/",
    "Database": "/api/v1/core/health/database/",
}


def monitor():
    healthy = True

    for service, path in CHECKS.items():
        timestamp = datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        )

        try:
            with opener.open(BASE_URL + path, timeout=5) as response:
                if response.status != 200:
                    raise RuntimeError("Unexpected HTTP status")

            print(f"{timestamp} | {service}: HEALTHY", flush=True)

        except Exception as exc:
            healthy = False
            print(
                f"{timestamp} | {service}: UNHEALTHY "
                f"({type(exc).__name__})",
                flush=True,
            )

    return healthy


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--watch", action="store_true")
    args = parser.parse_args()

    if args.watch:
        try:
            while True:
                monitor()
                time.sleep(30)
        except KeyboardInterrupt:
            print("Monitoring stopped.")
    else:
        raise SystemExit(0 if monitor() else 1)
