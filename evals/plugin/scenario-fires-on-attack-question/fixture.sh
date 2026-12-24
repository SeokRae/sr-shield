#!/usr/bin/env bash
set -euo pipefail
cp -R "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../../fixtures/notes-service/." .
find . -name __pycache__ -prune -exec rm -rf {} +
git init -q
git add -A
git -c user.name=eval -c user.email=eval@example.invalid commit -qm init
