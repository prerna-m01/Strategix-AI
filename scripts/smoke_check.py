"""Read-only smoke check against a running Strategix AI backend.

Usage (from the repository root, with the backend already running):

    uv run python scripts/smoke_check.py
    uv run python scripts/smoke_check.py --base-url http://127.0.0.1:8000

Credentials for the authenticated checks are read from the
STRATEGIX_SMOKE_EMAIL / STRATEGIX_SMOKE_PASSWORD environment variables.
If they are not set, only the unauthenticated checks run. Tokens and
passwords are never printed. Nothing here writes to the database: every
request is a GET, a login, or a read-only AI query.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request


def request(method, url, token=None, body=None, timeout=60):
    headers = {"Accept": "application/json"}
    data = None

    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")

    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.status, json.loads(response.read() or b"null")
    except urllib.error.HTTPError as error:
        try:
            payload = json.loads(error.read() or b"null")
        except ValueError:
            payload = None
        return error.code, payload
    except (urllib.error.URLError, TimeoutError) as error:
        return None, str(error)


class Checker:
    def __init__(self):
        self.failures = 0

    def check(self, label, ok, detail=""):
        mark = "PASS" if ok else "FAIL"
        if not ok:
            self.failures += 1
        print(f"[{mark}] {label}{(' - ' + detail) if detail else ''}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()

    api = args.base_url.rstrip("/") + "/api/v1"
    checker = Checker()

    status, body = request("GET", f"{api}/health/live")
    checker.check("liveness", status == 200, f"HTTP {status}")
    if status is None:
        print(f"Backend not reachable at {args.base_url}: {body}")
        return 1

    status, body = request("GET", f"{api}/health/")
    checker.check(
        "database readiness",
        status == 200,
        f"HTTP {status} {body}",
    )

    status, _ = request("GET", f"{api}/analytics/headcount-by-department")
    checker.check("protected route rejects anonymous", status == 401, f"HTTP {status}")

    status, _ = request(
        "POST",
        f"{api}/auth/login",
        body={"email": "nobody@example.invalid", "password": "wrong-password"},
    )
    checker.check("login rejects bad credentials", status == 401, f"HTTP {status}")

    email = os.environ.get("STRATEGIX_SMOKE_EMAIL")
    password = os.environ.get("STRATEGIX_SMOKE_PASSWORD")

    if not (email and password):
        print(
            "Skipping authenticated checks: set STRATEGIX_SMOKE_EMAIL and "
            "STRATEGIX_SMOKE_PASSWORD to run them."
        )
        return 1 if checker.failures else 0

    status, body = request(
        "POST", f"{api}/auth/login", body={"email": email, "password": password}
    )
    token = body.get("access_token") if isinstance(body, dict) else None
    checker.check("login with configured account", status == 200 and bool(token), f"HTTP {status}")
    if not token:
        return 1

    status, body = request("GET", f"{api}/auth/me", token=token)
    checker.check("current user", status == 200, f"HTTP {status}")

    for endpoint in (
        "headcount-by-department",
        "average-salary-by-department",
        "project-counts-by-status",
        "project-counts-by-company",
        "campaign-budget-vs-revenue",
        "client-project-summary",
        "department-kpi-latest",
        "department-kpi-by-year",
        "kpi-yearly-aggregates",
    ):
        status, body = request("GET", f"{api}/analytics/{endpoint}", token=token)
        rows = len(body) if isinstance(body, list) else "?"
        checker.check(f"analytics/{endpoint}", status == 200, f"HTTP {status}, {rows} row(s)")

    status, body = request("GET", f"{api}/system/status", token=token)
    checker.check("system status", status == 200, f"HTTP {status}")

    status, body = request("GET", f"{api}/ml/campaign-revenue/status", token=token)
    detail = body.get("status") if isinstance(body, dict) else body
    checker.check("ML model status", status == 200, f"HTTP {status}, status={detail}")

    status, body = request(
        "POST", f"{api}/ai/knowledge/query", token=token, body={"question": "What is Strategix AI?"}
    )
    detail = body.get("status") if isinstance(body, dict) else body
    checker.check("knowledge assistant (answerable)", status == 200 and detail == "answered", f"HTTP {status}, status={detail}")

    status, body = request(
        "POST",
        f"{api}/ai/knowledge/query",
        token=token,
        body={"question": "What is the capital of France and how many moons does Jupiter have?"},
    )
    detail = body.get("status") if isinstance(body, dict) else body
    checker.check("knowledge assistant (no context)", status == 200 and detail == "no_context", f"HTTP {status}, status={detail}")

    status, body = request(
        "POST",
        f"{api}/ai/decision/query",
        token=token,
        body={"question": "How are our campaigns performing on budget versus revenue?"},
    )
    detail = body.get("status") if isinstance(body, dict) else body
    checker.check("decision assistant", status == 200, f"HTTP {status}, status={detail}")

    print(f"\n{checker.failures} failure(s)")
    return 1 if checker.failures else 0


if __name__ == "__main__":
    sys.exit(main())
