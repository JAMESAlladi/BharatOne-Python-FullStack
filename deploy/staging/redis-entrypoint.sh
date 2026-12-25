#!/bin/sh
set -eu
umask 077

DIR=/run/bharatone-tls

mkdir -p "$DIR"

cp /cert-input/redis.pem "$DIR/server.pem"
cp /cert-input/redis.key "$DIR/server.key"
cp /cert-input/ca.pem "$DIR/ca.pem"

case "${REDIS_PASSWORD:?Required}" in
    *[!0-9a-f]*) exit 1 ;;
esac

[ "${#REDIS_PASSWORD}" -eq 64 ]

cat > "$DIR/redis.conf" <<CONF
bind 0.0.0.0
port 0
tls-port 6379
tls-cert-file $DIR/server.pem
tls-key-file $DIR/server.key
tls-ca-cert-file $DIR/ca.pem
tls-auth-clients no
protected-mode yes
requirepass $REDIS_PASSWORD
dir /data
appendonly yes
CONF

chown -R redis:redis "$DIR"
chmod 700 "$DIR"
chmod 600 "$DIR/server.key" "$DIR/redis.conf"

exec /usr/local/bin/docker-entrypoint.sh \
    redis-server "$DIR/redis.conf"
