"""Anonymous probes of each root/relation field and both mutations, without writes."""
import argparse
import json
from pathlib import Path

import httpx
from graphql import parse

FIELDS = [
    ("Query.courses", "{ courses(limit:1) { id } }"),
    ("Query.course", '{ course(id:"nope") { id } }'),
    ("Query.me", "{ me { id } }"),
    ("Query.students", "{ students(limit:1) { id } }"),
    ("Query.student", '{ student(id:"0") { id } }'),
    ("Query.enrollments", "{ enrollments(limit:1) { id } }"),
    ("Course.enrollments", "{ courses(limit:1) { enrollments { id } } }"),
    ("Student.enrollments", '{ student(id:"1") { enrollments { id } } }'),
    ("Student.email", '{ student(id:"1") { email } }'),
    ("Mutation.enroll", 'mutation { enroll(input:{courseId:"nope",studentId:"0"}) { userErrors { code } } }'),
    ("Mutation.likeCourse", 'mutation { likeCourse(id:"nope") { userErrors { code } } }'),
]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--json-output")
    args = parser.parse_args()
    results = []
    print(f"{'field':<24}anonymous")
    with httpx.Client(base_url=args.base_url, timeout=15, trust_env=False) as client:
        for name, query in FIELDS:
            parse(query)
            response = client.post("/graphql", json={"query": query})
            response.raise_for_status()
            body = response.json()
            errors = body.get("errors")
            message = errors[0]["message"] if errors else "open"
            results.append({"field": name, "status": response.status_code, "result": message, "body": body})
            print(f"{name:<24}{message}")
    if args.json_output:
        Path(args.json_output).write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
