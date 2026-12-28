"""Read-only HTTP audit of public source/private-route exposure; no response bodies logged.

A Streamlit SPA fallback can return HTML 200 for an unknown URL. This audit
checks that such responses are not source/config downloads; real-browser and
server-side guard checks are still required to establish which UI executes.
"""

import argparse
import json
from urllib.error import HTTPError
from urllib.parse import urljoin, urlparse
from urllib.request import urlopen

PATHS = (
    "internal_finance",
    "app/internal_finance.py",
    "internal_finance.py",
    "app/static/internal_finance.py",
    "app/static/business_example.json",
    "src/pestpredict/finance/business_example.json",
    ".streamlit/secrets.toml",
    ".private/business_assumptions.json",
    "?page=internal_finance&script=app/internal_finance.py",
)


def audit(base):
    parsed = urlparse(base)
    if parsed.hostname != "pestpredict-team-demo.onrender.com" and parsed.hostname not in (
        "localhost",
        "127.0.0.1",
    ):
        raise ValueError("Only the existing authorized production service or loopback may be audited")
    if parsed.scheme not in ("http", "https") or parsed.username or parsed.password:
        raise ValueError("Use an ordinary HTTP(S) app URL without credentials")
    results = []
    for path in PATHS:
        try:
            response = urlopen(urljoin(base.rstrip("/") + "/", path), timeout=60)
        except HTTPError as error:
            response = error
        with response:
            # Bounded inspection only; never write potentially private response content.
            body = response.read(1024 * 1024).decode("utf-8", errors="replace")
            status = response.code
            content_type = response.headers.get("Content-Type", "")
        denied = status in (403, 404)
        public_shell = status == 200 and "text/html" in content_type and "streamlit" in body.lower()
        suspicious = any(
            marker in body
            for marker in (
                "from pestpredict.financial_admin import main",
                "adoption_scenarios",
                "price_per_period",
                "PESTPREDICT_INTERNAL_FINANCE",
                "-----BEGIN",
                "aws_secret_access_key",
            )
        )
        if (not denied and not public_shell) or suspicious:
            raise ValueError(
                f"Unexpected public response for {path}: status={status}, type={content_type}; inspect privately"
            )
        results.append(
            {
                "path": path,
                "status": status,
                "result": "denied" if denied else "public Streamlit HTML shell; no source/config returned",
            }
        )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="https://pestpredict-team-demo.onrender.com/")
    args = parser.parse_args()
    print(json.dumps({"http_route_checks": audit(args.url)}, indent=2))


if __name__ == "__main__":
    main()
