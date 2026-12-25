"""Verify the local BharatOne Docker development stack."""

import json
import re
from urllib.request import (
    Request,
    build_opener,
    ProxyHandler,
)
from urllib.error import HTTPError

BASE_URL = "http://127.0.0.1:8080"

opener = build_opener(ProxyHandler({}))


def request(path, expected=200, payload=None):
    data = None
    headers = {"Accept": "application/json"}

    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"

    req = Request(
        BASE_URL + path,
        data=data,
        headers=headers,
    )

    try:
        with opener.open(req, timeout=15) as response:
            status = response.status
            body = response.read()

    except HTTPError as error:
        status = error.code
        body = error.read()

    assert status == expected, (
        f"{path}: expected {expected}, received {status}"
    )

    print(f"PASS: {path} — HTTP {status}")

    return body


homepage = request("/").decode()

assert "BharatOne" in homepage

shopping = request("/shopping").decode()

assert homepage == shopping

assets = re.findall(
    r'(?:src|href)="(/assets/[^"]+)"',
    homepage,
)

assert any(asset.endswith(".js") for asset in assets)
assert any(asset.endswith(".css") for asset in assets)

for asset in assets:
    request(asset)

request("/assets/missing-test.js", expected=404)

assert request("/frontend-health/").strip() == b"healthy"

health = json.loads(request("/api/health/"))

assert health["status"] == "healthy"

database = json.loads(
    request("/api/v1/core/health/database/")
)

assert database["database"] == "connected"

catalog = json.loads(
    request("/api/v1/catalog/products/")
)

assert "results" in catalog

request("/api/v1/payments/", expected=401)

request("/api/v1/auth/profile/", expected=401)

request(
    "/api/v1/payments/webhooks/razorpay/",
    expected=503,
    payload={},
)

print("\nALL DOCKER SMOKE TESTS PASSED")
