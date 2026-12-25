#!/bin/sh
set -eu
umask 077

DIR=/run/bharatone-tls

mkdir -p "$DIR"

cp /cert-input/db.pem "$DIR/server.pem"
cp /cert-input/db.key "$DIR/server.key"
cp /cert-input/ca.pem "$DIR/ca.pem"

cat > "$DIR/pg_hba.conf" <<'CONF'
local all all scram-sha-256
hostnossl all all all reject
hostssl all all all scram-sha-256
CONF

chown -R postgres:postgres "$DIR"
chmod 700 "$DIR"
chmod 600 "$DIR/server.key"

exec /usr/local/bin/docker-entrypoint.sh postgres \
    -c ssl=on \
    -c ssl_cert_file="$DIR/server.pem" \
    -c ssl_key_file="$DIR/server.key" \
    -c ssl_min_protocol_version=TLSv1.2 \
    -c hba_file="$DIR/pg_hba.conf"
