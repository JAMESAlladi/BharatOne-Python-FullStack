#!/usr/bin/env bash

set -euo pipefail
umask 077

cd "$(dirname "$0")/.."

DIR="secrets/staging"

if [ -e "$DIR" ]; then
    echo "Existing staging certificates preserved."
    exit 0
fi

mkdir -p "$DIR"

openssl req -x509 -newkey rsa:3072 \
    -nodes -sha256 -days 90 \
    -keyout "$DIR/ca.key" \
    -out "$DIR/ca.pem" \
    -subj "/CN=BharatOne Local Staging CA" \
    -addext "basicConstraints=critical,CA:TRUE,pathlen:0" \
    -addext "keyUsage=critical,keyCertSign,cRLSign"

generate_certificate() {
    local name="$1"
    local san="$2"

    openssl req -new -newkey rsa:2048 \
        -nodes \
        -keyout "$DIR/$name.key" \
        -out "$DIR/$name.csr" \
        -subj "/CN=$name"

    openssl x509 -req \
        -in "$DIR/$name.csr" \
        -CA "$DIR/ca.pem" \
        -CAkey "$DIR/ca.key" \
        -CAcreateserial \
        -out "$DIR/$name.pem" \
        -days 30 -sha256 \
        -extfile <(printf '%s\n' \
            "basicConstraints=CA:FALSE" \
            "keyUsage=digitalSignature,keyEncipherment" \
            "extendedKeyUsage=serverAuth" \
            "subjectAltName=$san")

    rm "$DIR/$name.csr"
}

generate_certificate db "DNS:db"
generate_certificate redis "DNS:redis"
generate_certificate https "DNS:localhost,IP:127.0.0.1"

chmod 600 "$DIR"/*.key
chmod 644 "$DIR"/*.pem

echo "Staging TLS certificates generated."
