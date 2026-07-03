"""Fetch the deployed service's OpenAPI spec.

Real deployment does an HTTP GET against the live service, optionally
attaching the auth header when the spec endpoint sits behind auth. Demo
seeds openapi.json from the checked-in fixture (jsonplaceholder does not
publish a machine-readable OpenAPI spec) so the generation step still has
a real, parseable spec to work with.
"""
import json
import os
import shutil
import sys
from pathlib import Path


# =============================================================================
# REAL PRODUCTION IMPLEMENTATION (kept for reference — NOT executed in the demo)
# =============================================================================
#
# import requests
#
# base_url = os.environ["DEV_API_URL"].rstrip("/")
# path     = os.environ.get("OPENAPI_PATH", "/openapi.json")
# auth     = os.environ.get("AUTH_HEADER", "").strip()
#
# headers = {"Accept": "application/json"}
# if auth and ":" in auth:
#     # AUTH_HEADER is emitted as "<Name>: <Value>" by prepare_auth_header.py
#     name, value = auth.split(":", 1)
#     headers[name.strip()] = value.strip()
#
# resp = requests.get(f"{base_url}{path}", headers=headers, timeout=30)
# resp.raise_for_status()
# spec = resp.json()
# Path("qa/artifacts/openapi.json").write_text(json.dumps(spec, indent=2))
# =============================================================================


def main() -> int:
    print("=" * 72)
    print("STAGE: Fetch live OpenAPI spec from deployed service")
    print("=" * 72)
    print()
    base_url = os.environ.get("DEV_API_URL", "").rstrip("/")
    path = os.environ.get("OPENAPI_PATH", "/openapi.json")
    print(f"  Real call would be: GET {base_url}{path}")
    print("  (with AUTH_HEADER attached when the spec endpoint is protected)")
    print()
    print("DEMO MODE: jsonplaceholder does not publish an OpenAPI spec, so we")
    print("           seed openapi.json from the checked-in fixture at")
    print("           qa/artifacts/openapi_seed.json.")
    print()
    src = Path("qa/artifacts/openapi_seed.json")
    dst = Path("qa/artifacts/openapi.json")
    shutil.copyfile(src, dst)
    spec = json.loads(dst.read_text())
    print(f"  {len(spec.get('paths', {}))} paths in spec")
    print(f"  written to {dst}")
    print()
    print("[OK] OpenAPI spec fetched.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
