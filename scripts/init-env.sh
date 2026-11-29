#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ -e .env ]; then
    echo ".env already exists."
    exit 0
fi
umask 077
key=$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')
sed "s/^FLEETOPS_JWT_SECRET=$/FLEETOPS_JWT_SECRET=$key/" .env.example > .env
echo "Created .env with a random signing key."
