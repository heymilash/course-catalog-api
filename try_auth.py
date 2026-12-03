"""Six login and identity checks; never print bearer tokens."""
import argparse

import httpx

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    args = parser.parse_args()
    with httpx.Client(base_url=args.base_url, timeout=15, trust_env=False) as client:
        def login(email, password):
            return client.post("/auth/login", data={"username": email, "password": password})

        def me(token=None):
            return client.get("/me", headers={"Authorization": f"Bearer {token}"} if token else {})

        good = login("aigerim@example.com", "aigerim-demo-pass")
        assert good.status_code == 200 and set(good.json()) == {"access_token", "token_type"}
        cases = [
            ("login: right password", good, 200, "bearer"),
            ("login: wrong password", login("aigerim@example.com", "wrong-password-123"), 401, "Incorrect email or password"),
            ("login: unknown email", login("nobody@example.com", "wrong-password-123"), 401, "Incorrect email or password"),
            ("/me without token", me(), 401, "Not authenticated"),
            ("/me with token", me(good.json()["access_token"]), 200, "aigerim@example.com"),
            ("/me garbage token", me("abc.def.ghi"), 401, "Invalid or expired token"),
        ]
    passed = 0
    for title, response, status, text in cases:
        challenge = response.headers.get("www-authenticate", "-")
        ok = (response.status_code == status and text in response.text
              and challenge == ("Bearer" if status == 401 else "-"))
        if status == 401:
            ok = ok and response.headers["content-type"] == "application/problem+json"
        if title == "/me with token":
            ok = ok and set(response.json()) == {"id", "email", "role", "studentId"}
        passed += ok
        print(f"{'ok  ' if ok else 'FAIL'} {title:<25} {response.status_code}  www-authenticate: {challenge}")
    print(f"{passed} of {len(cases)} as expected")
    raise SystemExit(passed != len(cases))
