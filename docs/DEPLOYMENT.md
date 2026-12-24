# BharatOne Deployment Guide

## Development Status

Day 9 backend development and commerce integration completed.

## Production Configuration

Settings module: config.production

Implemented safeguards:

- DEBUG disabled.
- Separate Django and JWT signing keys.
- Explicit allowed hostnames.
- HTTPS-only CORS and CSRF origins.
- Secure session and CSRF cookies.
- PostgreSQL TLS certificate verification.
- TLS Redis cache configuration.
- Initial HSTS configuration.
- Payment gateway disabled.

## Automated Verification

Run from the backend directory:

    python scripts/check_production_settings.py

Expected results:

- Production configuration check passed.
- Seven invalid configuration tests passed.
- No deployment check errors.

HSTS subdomain and preload warnings remain intentionally
unresolved until the actual HTTPS infrastructure is verified.

## Release Requirements

Before public deployment:

- Resolve the outstanding Pillow security advisory.
- Configure real deployment secrets securely.
- Verify PostgreSQL and Redis connectivity.
- Configure and test the HTTPS reverse proxy.
- Configure production static and media storage.
- Configure and verify background worker security.
- Test backups, restoration and monitoring.
- Complete functional frontend integration.
- Complete independent payment reconciliation testing.

Do not enable live payments or public untrusted-image
handling before the applicable security checks pass.

Production deployment is not yet approved.
