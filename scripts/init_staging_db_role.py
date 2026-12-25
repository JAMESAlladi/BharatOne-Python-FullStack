import re
import secrets
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
path = root / ".env.staging"

if path.stat().st_mode & 0o077:
    raise SystemExit("Staging credentials must have private permissions.")

values = dict(
    line.split("=", 1)
    for line in path.read_text().splitlines()
    if "=" in line and not line.startswith("#")
)

key = "BHARATONE_STAGING_APP_DB_PASSWORD"

password = values.get(key)

if not password:
    password = secrets.token_hex(32)

    with path.open("a") as file:
        file.write(f"{key}={password}\n")

if not re.fullmatch(r"[0-9a-f]{64}", password):
    raise SystemExit("Invalid application database password.")

sql = f"""
BEGIN;

SELECT 'CREATE ROLE bharatone_app'
WHERE NOT EXISTS (
    SELECT 1 FROM pg_roles
    WHERE rolname = 'bharatone_app'
)
\\gexec

ALTER ROLE bharatone_app WITH
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOREPLICATION NOBYPASSRLS
    PASSWORD '{password}';

REVOKE ALL ON DATABASE bharatone_staging FROM PUBLIC;

GRANT CONNECT ON DATABASE bharatone_staging
TO bharatone_app;

GRANT USAGE, CREATE ON SCHEMA public
TO bharatone_app;

COMMIT;

SELECT rolname, rolcanlogin, rolsuper,
       rolcreatedb, rolcreaterole
FROM pg_roles
WHERE rolname = 'bharatone_app';
"""

result = subprocess.run(
    [
        "docker", "compose",
        "--env-file", ".env.staging",
        "-f", "compose.staging.yaml",
        "exec", "-T", "db",
        "sh", "-c",
        'PGPASSWORD="$POSTGRES_PASSWORD" '
        'psql -X -v ON_ERROR_STOP=1 '
        '-U "$POSTGRES_USER" -d "$POSTGRES_DB"',
    ],
    cwd=root,
    input=sql,
    text=True,
    capture_output=True,
)

if result.returncode:
    raise SystemExit(
        "Database role initialization failed. "
        "Sensitive SQL output withheld."
    )

print(result.stdout)
print("Restricted staging database account configured.")
