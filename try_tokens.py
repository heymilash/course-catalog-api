"""One genuine token and eight invalid variants, against the local teaching API."""
import argparse
import base64
from datetime import datetime, timedelta, timezone
import json

import httpx
import jwt

from config import settings


def b64(data: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(data, separators=(",", ":")).encode()).rstrip(b"=").decode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--expected-passes", type=int, default=9)
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    claims = {"sub": "2", "iss": "course-catalog-api", "iat": now, "exp": now + timedelta(minutes=15)}

    def encode(**changes):
        return jwt.encode({**claims, **changes}, settings.secret_key, algorithm="HS256")

    valid = encode()
    header, payload, signature = valid.split(".")
    as_admin = {"sub": "1", "iss": "course-catalog-api", "exp": int((now + timedelta(minutes=15)).timestamp())}
    no_exp = {key: value for key, value in claims.items() if key != "exp"}
    cases = [
        ("valid token", valid, 200),
        ("expired", encode(exp=now - timedelta(minutes=1)), 401),
        ("signed with another key", jwt.encode(claims, "x" * 32, algorithm="HS256"), 401),
        ("another issuer", encode(iss="evil"), 401),
        ("no exp", jwt.encode(no_exp, settings.secret_key, algorithm="HS256"), 401),
        ("sub is not a number", encode(sub="abc"), 401),
        ("sub of missing user", encode(sub="999"), 401),
        ("payload edited, old signature", f"{header}.{b64(as_admin)}.{signature}", 401),
        ("alg none, no signature", f'{b64({"alg": "none", "typ": "JWT"})}.{b64(as_admin)}.', 401),
    ]
    passed = 0
    with httpx.Client(base_url=args.base_url, timeout=15, trust_env=False) as client:
        for title, token, status in cases:
            response = client.get("/me", headers={"Authorization": f"Bearer {token}"})
            ok = response.status_code == status
            if status == 401 and ok:
                ok = response.headers.get("www-authenticate") == "Bearer"
            passed += ok
            body = response.json()
            who = body.get("email") or body.get("detail")
            print(f"{'ok  ' if ok else 'FAIL'} {title:<31} {response.status_code}  {who}")
    print(f"{passed} of {len(cases)} as expected")
    raise SystemExit(passed != args.expected_passes)
