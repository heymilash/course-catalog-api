"""14 role/owner checks on seed data; clears web-security enrollments before/after cases."""
import argparse

import httpx
from sqlalchemy import delete

from db import SessionLocal
from models import Enrollment

ROWS = [
    ("GET /courses", "GET", "/courses", None, (200, 200, 200)),
    ("GET /me", "GET", "/me", None, (401, 200, 200)),
    ("GET /enrollments", "GET", "/enrollments", None, (401, 403, 200)),
    ("POST /enrollments, yourself", "POST", "/enrollments", {"courseId": "web-security", "studentId": 1}, (401, 201, None)),
    ("POST /enrollments, another", "POST", "/enrollments", {"courseId": "web-security", "studentId": 2}, (401, 403, 201)),
]


def clean():
    with SessionLocal() as db:
        db.execute(delete(Enrollment).where(Enrollment.course_id == "web-security"))
        db.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--expected-passes", type=int, default=14)
    args = parser.parse_args()
    total = passed = 0
    with httpx.Client(base_url=args.base_url, timeout=15, trust_env=False) as client:
        def login(email, password):
            response = client.post("/auth/login", data={"username": email, "password": password})
            response.raise_for_status()
            return response.json()["access_token"]

        roles = {"anonymous": None, "student": login("aigerim@example.com", "aigerim-demo-pass"),
                 "admin": login("admin@example.com", "admin-demo-password")}
        print(f"{'request':<34}" + "".join(f"{role:<20}" for role in roles))
        try:
            for title, method, path, body, expected in ROWS:
                cells = []
                for (role, token), want in zip(roles.items(), expected):
                    if want is None:
                        cells.append("-")
                        continue
                    clean()
                    response = client.request(method, path, json=body,
                        headers={"Authorization": f"Bearer {token}"} if token else {})
                    got = response.status_code
                    ok = got == want
                    if ok and got in (401, 403):
                        ok = (response.headers["content-type"] == "application/problem+json"
                              and response.headers.get("www-authenticate") == ("Bearer" if got == 401 else None))
                    total += 1
                    passed += ok
                    cells.append(str(got) if ok else f"{got} (want {want})")
                print(f"{title:<34}" + "".join(f"{cell:<20}" for cell in cells))
        finally:
            clean()
    print(f"{passed} of {total} as expected")
    raise SystemExit(passed != args.expected_passes)
