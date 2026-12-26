"""Private Razorpay test checkout demonstration."""

import json
import os
import re
import secrets
import subprocess
from getpass import getpass
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

root = Path(__file__).resolve().parents[1]

result_path = root / "tmp" / "razorpay-sandbox-result.json"
result_path.parent.mkdir(exist_ok=True)

if result_path.exists():
    raise SystemExit("Existing payment result found. Verify it first.")

code = """
import json
from uuid import uuid5, NAMESPACE_URL
from django.utils import timezone
from apps.payments.models import PaymentTransaction

payment = PaymentTransaction.objects.get(
    user__username="razorpay_sandbox_customer",
    idempotency_key=uuid5(
        NAMESPACE_URL,
        "bharatone-razorpay-demo-001-payment",
    ),
)

assert payment.is_test_mode
assert payment.payment_method == "card"
assert payment.status == "pending"
assert payment.order.status == "pending"
assert payment.gateway_order_id

reservations = payment.order.inventory_reservations.all()
assert reservations.exists()
assert all(
    reservation.is_reserved
    and reservation.expires_at > timezone.now()
    for reservation in reservations
), "Inventory reservation expired. Stop checkout."

print("CONFIG=" + json.dumps({
    "order_id": payment.gateway_order_id,
    "amount": payment.amount_in_paise,
    "currency": payment.currency,
    "name": "BharatOne Sandbox",
    "description": "Simulated card payment",
}))
"""

result = subprocess.run(
    [
        "docker", "compose",
        "--env-file", ".env.docker.dev",
        "-f", "compose.dev.yaml",
        "run", "--rm", "--no-deps", "-T",
        "backend", "python", "manage.py",
        "shell", "-c", code,
    ],
    cwd=root,
    capture_output=True,
    text=True,
    check=True,
)

line = next(
    line for line in result.stdout.splitlines()
    if line.startswith("CONFIG=")
)

config = json.loads(line.removeprefix("CONFIG="))

key_id = getpass("Enter Razorpay TEST Key ID: ").strip()

if not re.fullmatch(r"rzp_test_[A-Za-z0-9]+", key_id):
    raise SystemExit("Test key required.")

config["key"] = key_id

token = secrets.token_urlsafe(32)

page = """
<!DOCTYPE html>
<html>
<head>
<title>BharatOne Sandbox Checkout</title>
<script src="https://checkout.razorpay.com/v1/checkout.js"></script>
</head>
<body style="font-family:Arial;text-align:center;padding:60px">
<h1>BharatOne Sandbox Checkout</h1>
<p>Simulation only. No real money.</p>
<h2 id="amount"></h2>
<button id="pay">Pay with Razorpay Test Mode</button>
<p id="status">Awaiting test payment.</p>
<script>
const config = __CONFIG__;
const token = __TOKEN__;

document.getElementById("amount").textContent =
  "INR " + (config.amount / 100).toFixed(2);

document.getElementById("pay").onclick = function () {
  const options = {
    ...config,
    handler: async function (response) {
      const result = await fetch("/result", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Sandbox-Token": token
        },
        body: JSON.stringify(response)
      });

      document.getElementById("status").textContent =
        result.ok
        ? "Test response saved. Awaiting server verification."
        : "Response not saved. Stop and reconcile.";
    }
  };

  new Razorpay(options).open();
};
</script>
</body>
</html>
""".replace(
    "__CONFIG__", json.dumps(config).replace("<", "\\u003c")
).replace(
    "__TOKEN__", json.dumps(token)
)


class Handler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(page.encode())

    def do_POST(self):
        if (
            self.path != "/result"
            or self.headers.get("X-Sandbox-Token") != token
        ):
            self.send_error(403)
            return

        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length <= 4096:
                raise ValueError

            data = json.loads(self.rfile.read(length))

            if (
                data["razorpay_order_id"] != config["order_id"]
                or not re.fullmatch(
                    r"pay_[A-Za-z0-9]+",
                    data["razorpay_payment_id"],
                )
                or not re.fullmatch(
                    r"[a-fA-F0-9]{64}",
                    data["razorpay_signature"],
                )
            ):
                raise ValueError

            fd = os.open(
                result_path,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                0o600,
            )

            with os.fdopen(fd, "w") as file:
                json.dump(data, file)

        except (ValueError, KeyError, TypeError, OSError):
            self.send_error(400)
            return

        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Recorded")

        print("TEST PAYMENT RESPONSE SAVED — NOT YET VERIFIED")


print("Private checkout: http://127.0.0.1:8090")
HTTPServer(("127.0.0.1", 8090), Handler).serve_forever()
