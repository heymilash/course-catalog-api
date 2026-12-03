"""Check demo account count, roles, links and Argon2id passwords without printing hashes."""
from sqlalchemy import select

from db import SessionLocal
from models import User
from seed_users import USERS
from security import password_hash

if __name__ == "__main__":
    with SessionLocal() as db:
        users = {u.email: u for u in db.scalars(select(User))}
        checks = [
            (f"{len(USERS)} users in the table", len(users) == len(USERS)),
            ("every hash is argon2id", bool(users) and all(u.password_hash.startswith("$argon2id$") for u in users.values())),
            ("roles and student links", all(email in users and (users[email].role, users[email].student_id) == (role, sid)
                                           for email, role, sid, _ in USERS)),
            ("passwords match their hashes", all(email in users and password_hash.verify(password, users[email].password_hash)
                                                for email, _, _, password in USERS)),
        ]
    for title, ok in checks:
        print(f"{'ok  ' if ok else 'FAIL'} {title}")
    passed = sum(ok for _, ok in checks)
    print(f"{passed} of {len(checks)} as expected")
    raise SystemExit(passed != len(checks))
