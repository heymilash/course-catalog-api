"""Nine GraphQL checks: root permissions, field permissions, nullability and bad tokens."""
import argparse

import httpx


def first_error(response):
    return response.json()["errors"][0]["message"]


def name_and_email(response):
    student = response.json()["data"]["student"]
    return f"{student['name']}, email {student['email']}"


def email_only(response):
    return response.json()["data"]["student"]["email"]


def emails_of_enrollments(response):
    emails = [e["student"]["email"] for e in response.json()["data"]["enrollments"]]
    shown = sum(email is not None for email in emails)
    return f"{shown} shown, {len(emails) - shown} hidden"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--expected-passes", type=int, default=9)
    args = parser.parse_args()
    with httpx.Client(base_url=args.base_url, timeout=15, trust_env=False) as client:
        def login(email, password):
            response = client.post("/auth/login", data={"username": email, "password": password})
            response.raise_for_status()
            return response.json()["access_token"]

        student = login("aigerim@example.com", "aigerim-demo-pass")
        admin = login("admin@example.com", "admin-demo-password")
        me = "{ me { email role } }"
        student2 = '{ student(id:"2") { name email } }'
        cases = [
            ("me, no token", me, None, first_error, "Authentication required"),
            ("me, student", me, student, lambda r: " ".join(r.json()["data"]["me"].values()), "aigerim@example.com student"),
            ("students, student", "{ students { name } }", student, first_error, "Admin role required"),
            ("students, admin", "{ students { name } }", admin, lambda r: str(len(r.json()["data"]["students"])), "3"),
            ("student(2).email, student", student2, student, name_and_email, "Daniyar Bekov, email None"),
            ("student(1).email, student", '{ student(id:"1") { email } }', student, email_only, "aigerim@example.com"),
            ("student(2).email, admin", student2, admin, email_only, "daniyar@example.com"),
            ("enrollments -> student.email", "{ enrollments(limit:4) { student { email } } }", student, emails_of_enrollments, "2 shown, 2 hidden"),
            ("bad token", me, "abc.def.ghi", lambda r: f"HTTP {r.status_code}", "HTTP 401"),
        ]
        passed = 0
        for title, query, token, pick, expected in cases:
            response = client.post("/graphql", json={"query": query},
                                   headers={"Authorization": f"Bearer {token}"} if token else {})
            try:
                actual = pick(response)
            except (KeyError, IndexError, TypeError):
                actual = "?"
            ok = actual == expected and response.status_code == (401 if title == "bad token" else 200)
            if ok and title == "student(2).email, student":
                error = response.json()["errors"][0]
                ok = error["path"] == ["student", "email"] and error["message"] == "Not allowed to read this field"
            passed += ok
            print(f"{'ok  ' if ok else 'FAIL'} {title:<29} {actual}")
    print(f"{passed} of {len(cases)} as expected")
    raise SystemExit(passed != args.expected_passes)
