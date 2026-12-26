from getpass import getpass

import requests

key_id = getpass("Enter Razorpay Key ID: ").strip()
key_secret = getpass("Enter Razorpay Key Secret: ").strip()

if not key_id.startswith("rzp_test_"):
    raise SystemExit("Only test keys are permitted.")

if not key_secret:
    raise SystemExit("Secret key is required.")

try:
    response = requests.get(
        "https://api.razorpay.com/v1/orders",
        params={"count": 1},
        auth=(key_id, key_secret),
        timeout=15,
        allow_redirects=False,
    )
except requests.RequestException:
    raise SystemExit("Connection failed.")

print("HTTP Status:", response.status_code)

if response.status_code == 200:
    print("Razorpay sandbox connection successful.")
else:
    raise SystemExit("Authentication failed.")
