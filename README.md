# Course Catalog API - Lab 9

FastAPI, SQLAlchemy, PostgreSQL, Alembic, Strawberry GraphQL and JWT login with
roles and object/field permissions (Advanced Web Technologies, Labs 4-9).

[Backend](https://github.com/heymilash/course-catalog-api) ·
[Frontend](https://github.com/heymilash/course-catalog) ·
[Lab 6 SQL](https://github.com/heymilash/course-catalog-db).
Lab 8 is preserved by `before-lab9`, `lab8-defense`, and
[its archived README](docs/LAB8_README.md). Lab 7 has `lab7-defense`;
Lab 4 has `lab4-defense`. Main is the mandatory Lab 9 version, with the deliberately
open spots below. This is a teaching baseline for the final project, not a claim
that every API operation is secured. Lab 9 optional bonuses are not in main.

Russian instructions: [LAB9_DEFENSE.md](LAB9_DEFENSE.md).
Criterion audit: [docs/LAB9_ACCEPTANCE.md](docs/LAB9_ACCEPTANCE.md).

## How to run

Requires Python 3.11+, PostgreSQL 16+ with psql, Node.js/npm.
Verified: Python 3.14.2, PostgreSQL 17.4, SQLAlchemy 2.1.8, Alembic 1.20.1,
PyJWT 2.15.1, pwdlib 0.4.2, Strawberry 0.341.3, Next.js 16.3.5.

On an empty PostgreSQL server, once as postgres in database postgres:

```sql
CREATE ROLE catalog_app LOGIN PASSWORD 'change-me';
CREATE DATABASE course_catalog OWNER catalog_app;
```

If the role already exists, reuse it. `change-me` and the four demo account
passwords below are public classroom credentials, not production secrets.

In the backend folder, Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Set DATABASE_URL to your PostgreSQL host, port and database in .env.
# Generate and save a random key without printing it:
python -c "import secrets; from dotenv import set_key; set_key('.env', 'SECRET_KEY', secrets.token_hex(32))"
python -m alembic upgrade head
psql -h localhost -p 5432 -U catalog_app -d course_catalog -v ON_ERROR_STOP=1 -f seed.sql
python seed_users.py
python check_users.py
python -m alembic check
fastapi dev main.py
```

The psql database and port must match DATABASE_URL. For macOS/Linux activate
with `source .venv/bin/activate` and copy with `cp .env.example .env`.
SECRET_KEY has **no default**, is at least 32 characters, is read from .env or the
environment and never belongs in Git. .env.example has an empty value and the
generation command. A missing/short key fails startup. Do not use the example
placeholder as a key. ACCESS_TOKEN_MINUTES defaults to 15.

The chain `0001 -> 0002 -> 0003` builds an empty database; do not stamp an empty
database. 0003 creates only users, with the expected five constraint names,
a role CHECK and nullable unique student_id with ON DELETE SET NULL.
seed_users.py fills it with Argon2id password hashes.
An account survives deletion of its student profile; it then cannot act as another
student. `seed.sql` resets **users**, enrollments, students and courses; therefore
**always run seed_users.py after seed.sql**. It creates four accounts and resets
their ids. Failed inserts may leave identity gaps.

| E-mail | Role | Student profile | Public teaching password |
|---|---|---|---|
| admin@example.com | admin | none | admin-demo-password |
| milana@example.com | student | 1 | milana |
| daniyar@example.com | student | 2 | daniyar-demo-pass |
| asel@example.com | student | 3 | asel-demo-password |

User id and student id differ: Milana is user **2**, linked to student **1**.
The login account was renamed at the user's request; the original student 1
profile (Aigerim) and historical experiment logs remain unchanged.
JWT sub is the **user id**. Neither UserOut nor GraphQL User exposes password_hash.
Token response names are access_token/token_type (OAuth2), other JSON uses camelCase.

REST docs: http://localhost:8000/docs. Use **Authorize**, enter a demo email in
username and its password; leave other fields empty. Login is a form, not JSON:

```powershell
curl.exe -i http://localhost:8000/auth/login -d username=milana@example.com -d password=milana
```

GraphiQL: http://localhost:8000/graphql. Paste a token into its Headers panel
only locally, and do not put it in screenshots/repository logs:

```json
{"Authorization":"Bearer <access_token>"}
```

```graphql
{ me { email role } }
```

The student account Milana can read its linked profile's email. Another student's name is still public,
while their protected email is null with an error path:

```graphql
{ student(id: "2") { name email } }
```

Expected authenticated response: Daniyar's name, email null,
`Not allowed to read this field`, path `["student","email"]`.
Without a token, GraphQL me/students denials are HTTP 200 with errors.
A supplied invalid token is rejected **before GraphQL**, HTTP 401 Problem Details.
All 401 responses carry WWW-Authenticate: Bearer; 403 responses do not.

In another backend terminal with .venv active:

```powershell
python check_users.py
python try_auth.py
python try_tokens.py
python try_timing.py
python try_access.py
python try_errors.py
python try_graphql_access.py
python try_graphql.py
python try_n_plus_1.py
python measure.py
python scan_routes.py
python scan_graphql.py
```

Expected: 4/4, 6/6, 9/9, similar protected timing medians, 14/14, 5/5, 9/9, 8/8;
N+1 script 4/4 SQL (three data queries plus one user lookup).
The unchanged anonymous measurement remains REST 5 requests / 2 rounds / 1145 bytes /
5 SQL, GraphQL 1 / 1 / 339 / 3. Response bytes can vary slightly with timestamps.
All HTTP scripts accept `--base-url`; they do not print tokens. try_access.py
clears web-security enrollments between cases: run it on the teaching seed data.
The two scanners use empty bodies/nonexistent ids and were checked to preserve rows.

In the frontend repository:

```powershell
npm ci
# Create .env.local using the API address below.
npm run dev
```

```dotenv
API_URL=http://localhost:8000
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Open http://localhost:3000/login and /account in Chrome/Edge/Firefox on localhost.
The login Server Action sends credentials to the API as a form; it stores the JWT
only in the session cookie, not in localStorage or page props. Flags: HttpOnly,
Secure, SameSite=Lax, Path=/, Max-Age=900. On a wrong password, the generic message
appears, email stays and password clears. proxy.ts checks cookie presence; the
server-only DAL verifies the token via /me next to the data. React cache() only
deduplicates within the current render/request, not between users.

Existing Lab 5/8 pages remain; no extra fields have been closed outside this lab's
permissions matrix. The Lab 8 bonus createStudent mutation was removed from the
main Lab 9 schema to match the specified 11-field scanner and 16-row report;
its implementation remains in the before-lab9 snapshot. The Lab 8 shared name
rule and validation Problem Details handler remain. Thus 422 validation responses
use application/problem+json here instead of the handout's pre-bonus JSON example;
try_errors.py verifies the actual validation-error type. Authentication 401/403
and all required test counts match the assignment.

### Prepared local workspace

| Lab | Backend folder | PostgreSQL database | API |
|---|---|---|---|
| 6 | course-catalog-db | localhost:5436/course_catalog | SQL / pgAdmin |
| 7 | course-catalog-api-lab7 | localhost:5437/course_catalog | 8007 |
| 8 | course-catalog-api-lab8 | localhost:5437/course_catalog_lab8 | 8008 |
| 9 | course-catalog-api | localhost:5437/course_catalog_lab9 | **8009** |

Start the prepared cluster and Lab 9 API from course-catalog-api:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-Lab9.ps1
```

Open http://localhost:8009/docs or /graphql. The frontend's ignored .env.local
points to http://127.0.0.1:8009. Leave the server open; run scripts in a second
terminal with `--base-url http://localhost:8009`. `-CheckOnly` verifies the database
and Alembic, `-Database` opens psql. Helpers for older labs belong to the preserved
folders; do not run Lab 6 schema.sql against a migrated database.

The isolated Lab 9 database was backed up outside Git, dropped, recreated and
initialized with all three migrations, seed.sql and seed_users.py. All scripts
above passed sequentially, counts are **6/3/6/4**, Alembic head is **0003**, and
Lab 7/8 databases remain at 0002. Actual output:
[07-clean-start.txt](experiments/lab9/07-clean-start.txt).
Next.js lint and build passed; /login and /account are dynamic and Proxy is present.

Real HTTP submissions of the rendered Server Action forms verified the wrong
password, preserved email, cleared password, successful login, actual Set-Cookie
flags, account rendering without JWT/hash in HTML, logout cookie expiry and forged
cookie rejection. [Evidence](experiments/lab9/05-frontend-server-actions.json).
The browser connector was unavailable; visual DevTools/document.cookie inspection
has **not** been claimed. In DevTools the session cookie must have the flags above;
`document.cookie` must not contain session (an unrelated language cookie may appear).

## Access matrix

Actual `try_access.py`: **14 of 14 as expected**. Admin has no student profile,
so its "enroll yourself" cell is not applicable. Role is loaded from users on
each authenticated request, never trusted from a token claim.

| Request | Anonymous | Student | Administrator |
|---|---:|---:|---:|
| GET /courses | 200 | 200 | 200 |
| GET /me | 401 | 200 | 200 |
| GET /enrollments | 401 | 403 | 200 |
| POST /enrollments, yourself | 401 | 201 | - |
| POST /enrollments, another student | 401 | 403 | 201 |

POST owner checks compare user.student_id with the requested studentId, not user.id.
Anonymous is stopped before the route, wrong role/owner gets 403, and an admin
may enroll anyone. Known domain errors still come from shared services.

## Open spots

Exactly **16 rows** from the scanners: 8 REST and 8 GraphQL entries are open
without a token. A 404 for id 0 or a 422 for an empty body is **not** proof of auth;
it means the request reached lookup/validation. These spots are deliberately not
closed in this lab, as required; the final project must enforce its full matrix.
Proofs: [REST](experiments/lab9/07-rest-scanner.json),
[GraphQL](experiments/lab9/07-graphql-scanner.json).

| Route or field | Verdict | How to close it |
|---|---|---|
| GET / | By design: minimal health response | Keep public; avoid internal diagnostics |
| GET /courses | By design: public catalog | Keep public with bounded pagination |
| GET /courses/{id} | By design: public course details | Keep public; return no personal data |
| POST /courses/{id}/like | Hole: anonymous caller inflates likes | CurrentUser, one stored like per user and rate limits |
| POST /students | Hole: anonymous creation of arbitrary student profiles | Explicit registration flow or admin-only profile creation, validation and quotas |
| GET /students/{id} | Hole: anonymous reads profile and email | CurrentUser plus self/admin check; whitelist public fields separately |
| GET /students/{id}/enrollments | Hole: anonymous reads another student's course list | Self/admin check using authenticated student link |
| GET /stats/courses | By design: only aggregate course counts here | Keep aggregates public if policy permits; otherwise admin |
| GraphQL courses | By design: public catalog | Keep public with query protections |
| GraphQL course | By design: public course details | Keep public and exclude personal fields |
| GraphQL student | Hole: name/relations public though email is protected | Self/admin on private profile/relations, or separate public type |
| GraphQL enrollments | Hole: anonymous sees all enrollment relations | Admin permission or owner-filtered resolver |
| GraphQL Course.enrollments | Hole: anonymous enumerates students enrolled in a course | Field-level admin/self policy; separate aggregate counts |
| GraphQL Student.enrollments | Hole: anonymous reads a student's course list | Self/admin permission on the relation field |
| GraphQL enroll | Hole: anonymous enrolls anyone although equivalent REST action is protected | Shared authorization policy and current-user-derived owner, for both entrances |
| GraphQL likeCourse | Hole: anonymous inflates likes | Shared authenticated like policy and per-user uniqueness/rate limit |

Student profiles and course lists should normally be self/admin, while the public
catalog can remain anonymous. Closing only REST leaves GraphQL's equivalent
operation open. A future default-closed router prevents forgotten REST checks;
GraphQL still needs equivalent permissions on operations, objects and fields.

## Threat table

| Where | What can break | How covered here | How checked |
|---|---|---|---|
| Login form | Registered-email enumeration, brute force | Same 401 text/challenge; Argon2id verification even for unknown user using DUMMY_HASH; no attempt limiter yet | try_auth 6/6; experiment 2: protected 73.44/73.81 ms, unprotected 4.68/74.16 ms |
| Passwords and key | Password-table leak or predictable signing key | Argon2id m=65536,t=3,p=4; salted hashes; SECRET_KEY required, >=32 characters, random and ignored by Git | check_users 4/4; experiment 1 missing/short startup failures and different salts; one hash 74.84 ms |
| Token and role | Forged/expired/wrong-issuer token; stale privileges | HS256 server-side allowlist, required exp/sub/iss, issuer, numeric subject, DB user lookup; role read per request | try_tokens 9/9; experiment 3 unsafe decoder 3/9; experiment 4 same token 200/403/200 or 403/200/403 |
| Object permissions | BOLA, missed routes, alternate GraphQL paths | REST CurrentUser/AdminUser and owner check; email permission on Student type field; other holes reported above | Access 14/14; experiment 5 without owner 13/14; GraphQL 9/9; experiment 6 path-only/non-null both 7/9; scanners |
| Cookie and Next.js | Token read by JS, CSRF, forged cookie, proxy-only checks | HttpOnly/Secure/Lax/Path=/, 900 seconds; Server Actions; proxy presence check plus server-only verifySession using API /me | Actual Server Action HTTP check and Set-Cookie flags; experiment 7 forged cookie blocked, without DAL opened 200; visual browser check pending |
| Logout and lifetime | Copied token still valid after browser logout | Cookie deleted; 15-minute expiry; no immediate per-token revocation | Experiment 8: account redirects after logout, copied token still gets /me 200 |

**Deliberately not closed: login attempts.** I would use an atomic shared Redis
counter with TTL and rate limits combining IP/account/global budgets, not a dict
inside one process: several workers would each have a separate allowance. This
adds storage, operations, latency and failure policy. A hard limit on email alone
lets an attacker lock out a victim by submitting their email repeatedly. A DB
counter is another option but creates writes/contention on the main database.

**Deliberately not closed: token revocation after logout.** For this project I
would choose token_version: /me already reads users, so comparing a version adds
no extra SELECT, but needs a migration, a ver claim and a write on logout-all.
It invalidates all a user's devices rather than one token separately; selective
revocation needs jti/session storage with cleanup and a lookup. Short access-token
lifetime plus stored/rotated refresh tokens is another design with more state.
The current Log out guarantees cookie removal in this browser, **not** revocation
of copied JWT strings. Signature verification is stateless; our application still
loads the user/role once per authenticated request.

## Experiment log

All eight experiments were actually run against isolated Lab 9 data. Every
temporary unsafe source edit was restored; no valid JWT or signing key is in
these logs. Results: [experiments/lab9](experiments/lab9).

| # | Experiment | What I saw | Cause | How fixed/restored |
|---|---|---|---|---|
| 1 | Missing/short key; same password hashed twice | Settings refused both; Argon2id v19, 64 MiB/3 passes/4 threads, 74.84 ms; two distinct salts, both verify, wrong password fails | No insecure fallback; fresh salt per hash | Restored random key; [proof](experiments/lab9/experiment-01-key-and-hash.json) |
| 2 | Login timing with/without DUMMY_HASH | Protected 73.44/73.81 ms; unprotected 4.68/74.16 ms, 15.8 times difference; restored medians close again | Early return skips expensive verification for unknown email | Restored always-verify logic; [protected](experiments/lab9/experiment-02-protected.json), [unprotected](experiments/lab9/experiment-02-unprotected.json), [restored](experiments/lab9/experiment-02-restored.json) |
| 3 | Nine token cases; verification disabled | 9/9 normally, 3/9 unsafe; edited/unsigned token became admin@example.com | Decoder without verification trusts attacker claims and drops expiry/issuer checks | Restored algorithms/issuer/require and signature verification, 9/9; [unsafe run](experiments/lab9/experiment-03-verification-off.txt) |
| 4 | Role changes with same token | Admin 200 -> 403 -> 200; student 403 -> 200 -> 403 | Role fetched from DB on each request, absent from JWT | Restored both roles; [proof](experiments/lab9/experiment-04-live-roles.json) |
| 5 | Removed REST owner check | Access matrix 13/14; Aigerim created a web-security enrollment for Daniyar (201), confirmed by SQL | Authentication alone does not authorize another student's object | Deleted test row, restored owner check; 14/14; [BOLA](experiments/lab9/experiment-05-bola.json) |
| 6 | Closed root path only; then protected non-null email | Both broken variants 7/9; other paths leaked email, then denial nulled whole student/list | Type reachable by multiple paths; non-null error propagation | Restored nullable field permission; 9/9; [raw results](experiments/lab9/experiment-06-field-and-null.json) |
| 7 | Forged session cookie; removed DAL | With DAL no-cookie/forged both 307; proxy-only forged cookie opened secret test page (200) | Cookie existence is not token authenticity | Restored verifySession; forged cookie 307, API /me 401; [proof](experiments/lab9/experiment-07-forged-cookie.json) |
| 8 | Logout then reused copied JWT | Logout expired cookie and account redirected, copied token still returned /me 200 | No token revocation state; exp remains valid up to 15 minutes | Left required short-lived core behavior and documented revocation proposal; [proof](experiments/lab9/experiment-08-logout-token.json) |

The readable JWT experiment decoded only header/payload without a key: alg HS256,
typ JWT, sub/iss/iat/exp, with exp-iat=900 and signature length 43 base64url chars.
This is signing, not encryption; never put passwords/private secrets in claims.
[Recorded metadata, token omitted](experiments/lab9/02-readable-claims.json).

Experiment 1: plain SHA-256 is too fast and not memory-hard for stored passwords;
Argon2id deliberately makes each guess expensive. Salt/parameters are embedded in
the stored hash, so no separate salt column is needed. No default key means a
deployment cannot silently share an attacker-known "secret".

Experiment 3: signature verification is foundational because otherwise anyone
can replace sub with the admin id. In the unsafe run, expiry, other-key, issuer,
missing-exp, edited-payload and none-alg cases became accepted; only int conversion
and absent-user lookup still stopped their two cases. Numeric subjects outside
the PostgreSQL bigint range are also rejected before a lookup.

Experiment 4 costs one user SELECT per authenticated request. For infrequent
privilege changes, short-lived role claims can trade immediate revocation for less
lookup traffic; for sensitive operations I would favor current server-side rights.
Experiment 5 differed from token forgery: the identity was genuine, but permission
on the target object was missing. Request audit logs with authenticated user id
would help attribute the change; enrollments itself has no created_by field.

Experiment 6: protection sits on the **type's field**, not just the root path.
Without nullable email, a denial nulled student and lost its permitted name; through
non-null enrollment.student it propagated to the entire response.
Experiment 7 proves the DAL belongs next to any private data/page/Server Action,
not only in a shared layout or proxy. HttpOnly prevents reading the token through
document.cookie, while localStorage would expose it to injected JavaScript;
HttpOnly does not by itself stop an injected script sending authenticated actions.

## Decisions

1. **Current role from the database.** JWT identifies a user, not their current
   permissions. One user SELECT per authenticated request buys immediate role
   changes and deleted-user rejection; experiment 4 worked without issuing a new
   token. A role embedded in a token would remain stale until expiry or revocation.
2. **Nullable permission on the type field.** Student can be reached from students,
   student(id) or enrollments. A field permission covers every path, and nullable
   email preserves allowed fields while reporting the refusal and its path.
   Experiment 6 demonstrated both a leak from path-only protection and destructive
   null propagation from non-null protection.
3. **Proxy plus DAL.** proxy.ts cheaply redirects missing-cookie requests, but any
   made-up cookie passes that check. verifySession submits the token to the API
   and verifies it next to the protected data; the forged cookie in experiment 7
   then fails. Authorization is enforced at the API too, not trusted to navigation.

Technical references: [PyJWT verification](https://pyjwt.readthedocs.io/en/latest/usage.html),
[Next.js authentication](https://nextjs.org/docs/app/guides/authentication),
[Next.js cookies](https://nextjs.org/docs/app/api-reference/functions/cookies).
