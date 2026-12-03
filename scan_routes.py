"""Read OpenAPI and probe safe nonexistent ids/empty bodies for three roles on seed data."""
import argparse
import json
from pathlib import Path
import re

import httpx

SKIP = {"/auth/login", "/graphql"}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--json-output")
    args = parser.parse_args()
    results = []
    with httpx.Client(base_url=args.base_url, timeout=15, trust_env=False) as client:
        def login(email, password):
            response = client.post("/auth/login", data={"username": email, "password": password})
            response.raise_for_status()
            return response.json()["access_token"]

        roles = {"anonymous": None, "student": login("aigerim@example.com", "aigerim-demo-pass"),
                 "admin": login("admin@example.com", "admin-demo-password")}
        response = client.get("/openapi.json")
        response.raise_for_status()
        routes = [(method.upper(), path) for path, methods in response.json()["paths"].items()
                  for method in methods if path not in SKIP and method in {"get", "post", "put", "patch", "delete", "head", "options"}]
        print(f"{'route':<44}" + "".join(f"{role:<12}" for role in roles))
        for method, path in routes:
            # This scanner is for this teaching API. id 0 and empty bodies cannot create data.
            url = re.sub(r"\{[^}]+\}", "0", path)
            codes = {}
            for role, token in roles.items():
                response = client.request(method, url, json={} if method in {"POST", "PUT", "PATCH"} else None,
                    headers={"Authorization": f"Bearer {token}"} if token else {})
                codes[role] = response.status_code
                if response.status_code >= 500:
                    raise RuntimeError(f"Unexpected server failure for {method} {path}")
            results.append({"route": f"{method} {path}", "codes": codes,
                            "open": codes["anonymous"] not in (401, 403)})
            print(f"{method + ' ' + path:<44}" + "".join(f"{code:<12}" for code in codes.values()))
    print("\nopen without a token:")
    for row in results:
        if row["open"]:
            print("  " + row["route"])
    if args.json_output:
        Path(args.json_output).write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
