"""
Automated testing package for BharatOne Payment Management.

Test coverage includes:

1. Payment transaction models
2. Payment attempt models
3. Refund models
4. Webhook event models
5. Payment validators
6. Razorpay gateway integration
7. Payment transaction services
8. Payment signature verification
9. Webhook processing
10. Refund services
11. REST API serializers
12. REST API endpoints
13. Security and permissions

All external payment gateway requests must be mocked.
Live financial transactions are strictly prohibited.
"""

TEST_SUITE_NAME = "BharatOne Payment Management Tests"

TEST_ENVIRONMENT = "test"

LIVE_PAYMENTS_ALLOWED = False
