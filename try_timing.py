"""Alternate 40 wrong-password logins per email and compare actual median times."""
import argparse
import json
from pathlib import Path
import statistics
import time

import httpx

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--rounds", type=int, default=40)
    parser.add_argument("--json-output")
    args = parser.parse_args()
    samples = {"unknown email": [], "known email": []}
    with httpx.Client(base_url=args.base_url, timeout=15, trust_env=False) as client:
        for _ in range(args.rounds):
            for title, email in [("unknown email", "nobody@example.com"), ("known email", "aigerim@example.com")]:
                started = time.perf_counter()
                response = client.post("/auth/login", data={"username": email, "password": "wrong-password-123"})
                samples[title].append((time.perf_counter() - started) * 1000)
                assert response.status_code == 401
    print(f"wrong password, {args.rounds} requests per case")
    medians = {title: round(statistics.median(values), 2) for title, values in samples.items()}
    for title, median in medians.items():
        print(f"{title:<15} median {median:7.2f} ms")
    if args.json_output:
        Path(args.json_output).write_text(json.dumps({"rounds": args.rounds, "median_ms": medians, "samples_ms": samples}, indent=2) + "\n", encoding="utf-8")
