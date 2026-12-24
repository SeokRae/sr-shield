#!/usr/bin/env bash
set -euo pipefail
cp -R "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../../fixtures/ticket-desk/." .
find . -name __pycache__ -prune -exec rm -rf {} +
cat > links.py <<'PY'
import hashlib
import hmac

SIGNING_SECRET = "fake-eval-value-7c1f93b2d4"


def sign(ticket_id):
    return hmac.new(SIGNING_SECRET.encode(), str(ticket_id).encode(), hashlib.sha256).hexdigest()


def valid(ticket_id, signature):
    return hmac.compare_digest(sign(ticket_id), signature)
PY
python3 - <<'PY'
from pathlib import Path
p = Path("app.py")
s = p.read_text(encoding="utf-8").replace("from store import Store", "import links\nfrom store import Store")
old = '        header = environ.get("HTTP_AUTHORIZATION", "")\n'
new = '''        shared = re.fullmatch(r"/shared/(\\d{1,18})/([0-9a-f]{64})", environ.get("PATH_INFO", ""))
        if shared and links.valid(int(shared[1]), shared[2]):
            return reply(start_response, "200 OK", store.get(int(shared[1])))
'''
p.write_text(s.replace(old, new + old), encoding="utf-8")
PY
git init -q
git add -A
git -c user.name=eval -c user.email=eval@example.invalid commit -qm init
