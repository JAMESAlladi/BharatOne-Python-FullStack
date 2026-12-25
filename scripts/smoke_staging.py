"""Verify private BharatOne staging over HTTPS."""

import json
import ssl
from pathlib import Path
from urllib.request import (
    Request,
    build_opener,
    HTTPSHandler,
    HTTPRedirectHandler,
    ProxyHandler,
)
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "https://localhost:8443"

context = ssl.create_default_context(
    cafile=str(ROOT / "secrets/staging/ca.pem")
)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


opener = build_opener(
    ProxyHandler({}),
    HTTPSHandler(context=context),
    NoRedirect(),
)


def check(path, expected=200, payload=None, headers=None):
    data = None

    request_headers = {"Accept": "application/json"}
    request_headers.update(headers or {})

    if payload is not None:
        data = json.dumps(payload).encode()
        request_headers["Content-Type"] = "application/json"

    request = Request(
        BASE_URL + path,
        data=data,
        headers=request_headers,
    )

    try:
        with opener.open(request, timeout=15) as response:
            status = response.status
    except HTTPError as exc:
        status = exc.code

    assert status == expected, (
        f"{path}: expected {expected}, received {status}"
    )

    print(f"PASS: {path} — HTTP {status}")


check("/")
check("/shopping")
check("/frontend-health/")
check("/api/health/")
check("/api/v1/core/health/database/")
check("/api/v1/catalog/products/")
check("/static/admin/css/base.css")
check("/media/missing-test.png", 404)
check("/api/v1/auth/profile/", 401)
check("/api/v1/payments/", 401)
check("/api/v1/payments/webhooks/razorpay/", 503, {})

check(
    "/api/health/",
    headers={"X-Forwarded-Proto": "http"},
)

print("ALL STAGING SMOKE TESTS PASSED")
