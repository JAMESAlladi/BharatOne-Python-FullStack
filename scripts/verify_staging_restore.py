import subprocess
import sys
import uuid
from pathlib import Path

root = Path(__file__).resolve().parents[1]
backup = Path(sys.argv[1]).resolve()

assert backup.is_relative_to(root / "database_backups" / "staging")
assert backup.is_file()
assert backup.stat().st_size > 0

restore_db = "bharatone_restore_" + uuid.uuid4().hex[:12]

command = [
    "docker", "compose",
    "--env-file", ".env.staging",
    "-f", "compose.staging.yaml",
    "exec", "-T", "db",
    "sh", "-c",
    'export PGPASSWORD="$POSTGRES_PASSWORD" '
    'PGUSER="$POSTGRES_USER" PGHOST=db '
    'PGSSLMODE=verify-full '
    'PGSSLROOTCERT=/run/bharatone-tls/ca.pem; '
    'exec "$@"',
    "sh",
]


def run(*args, **kwargs):
    return subprocess.run(
        command + list(args),
        cwd=root,
        check=True,
        **kwargs,
    )


run(
    "createdb",
    "--maintenance-db=postgres",
    "--template=template0",
    restore_db,
)

try:
    with backup.open("rb") as archive:
        run(
            "pg_restore",
            "--exit-on-error",
            "--single-transaction",
            "--no-owner",
            "--no-privileges",
            "--dbname=" + restore_db,
            stdin=archive,
        )

    query = "SELECT COUNT(*) FROM django_migrations"

    original = run(
        "psql", "-XAt", "-d", "bharatone_staging",
        "-c", query,
        capture_output=True, text=True,
    ).stdout.strip()

    restored = run(
        "psql", "-XAt", "-d", restore_db,
        "-c", query,
        capture_output=True, text=True,
    ).stdout.strip()

    assert original == restored

    print("Original migration records:", original)
    print("Restored migration records:", restored)
    print("BACKUP RESTORATION TEST PASSED")

finally:
    run(
        "dropdb",
        "--maintenance-db=postgres",
        restore_db,
    )
    print("Temporary restore database removed.")
