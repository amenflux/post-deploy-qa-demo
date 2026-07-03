"""Team-secrets bundle fetch — Centrify DataVault.

In production this script authenticates to a Centrify tenant with the
plaintext CENTRIFY_USERNAME / CENTRIFY_PASSWORD produced by the earlier
Fernet-decryption step, resolves the named team bundle to its secret ID
via a Redrock query, retrieves the secret contents, and exports every
key/value pair into $GITHUB_ENV.

Public demo behaviour: the vault call is short-circuited. The team bundle
is read from the DEMO_TEAM_BUNDLE_JSON environment variable (populated
from a GitHub Actions secret in the workflow), and if that is not set a
hardcoded placeholder bundle pointing at jsonplaceholder.typicode.com is
returned so the pipeline runs end-to-end without any secrets configured.
"""
import json
import os
import sys

# =============================================================================
# REAL PRODUCTION IMPLEMENTATION (kept for reference — NOT executed in the demo)
# =============================================================================
#
# The block below is the exact HTTP flow the production implementation uses.
# Every URL, header, and payload is reproduced faithfully. It is commented
# out because the demo runs on a public GitHub runner without vault access.
#
# ------------------------------------------------------------------------------
# import requests
#
# CENTRIFY_ENDPOINT     = f"https://{os.environ['CENTRIFY_CNAME_PREFIX']}.my.centrify.net"
# CENTRIFY_APP_ID       = os.environ["CENTRIFY_APP_ID"]
# CENTRIFY_SCOPE        = os.environ["CENTRIFY_SCOPE"]
# CENTRIFY_USERNAME     = os.environ["CENTRIFY_USERNAME"]   # from decrypt step
# CENTRIFY_PASSWORD     = os.environ["CENTRIFY_PASSWORD"]   # from decrypt step
# BUNDLE_NAME           = os.environ["CENTRIFY_BUNDLE_NAME"]
#
# # ---- Step 1: OAuth2 client-credentials grant --------------------------------
# token_resp = requests.post(
#     f"{CENTRIFY_ENDPOINT}/oauth2/token/{CENTRIFY_APP_ID}",
#     headers={
#         "X-CENTRIFY-NATIVE-CLIENT": "1",
#         "Content-Type": "application/x-www-form-urlencoded",
#     },
#     data={
#         "grant_type":    "client_credentials",
#         "scope":         CENTRIFY_SCOPE,
#         "client_id":     CENTRIFY_USERNAME,
#         "client_secret": CENTRIFY_PASSWORD,
#     },
#     timeout=30,
# )
# token_resp.raise_for_status()
# bearer = token_resp.json()["access_token"]
#
# auth_headers = {
#     "X-CENTRIFY-NATIVE-CLIENT": "1",
#     "Content-Type": "application/json",
#     "Authorization": f"Bearer {bearer}",
# }
#
# # ---- Step 2: Resolve the bundle name to its secret ID -----------------------
# query_resp = requests.post(
#     f"{CENTRIFY_ENDPOINT}/Redrock/query",
#     headers=auth_headers,
#     data=json.dumps({
#         "Script": f"SELECT ID FROM DataVault WHERE SecretName = '{BUNDLE_NAME}'",
#     }),
#     timeout=30,
# )
# query_resp.raise_for_status()
# results = query_resp.json()["Result"]["Results"]
# if not results:
#     raise RuntimeError(f"Bundle '{BUNDLE_NAME}' not found in Centrify vault")
# secret_id = results[0]["Row"]["ID"]
#
# # ---- Step 3: Retrieve the secret contents -----------------------------------
# secret_resp = requests.post(
#     f"{CENTRIFY_ENDPOINT}/ServerManage/RetrieveSecretContents",
#     headers=auth_headers,
#     data=json.dumps({"ID": secret_id}),
#     timeout=30,
# )
# secret_resp.raise_for_status()
# secret_text = secret_resp.json()["Result"]["SecretText"]
#
# # The secret payload is a JSON object of key/value pairs, one per bundle key.
# bundle = json.loads(secret_text)
# for key, value in bundle.items():
#     if key not in NON_SENSITIVE:
#         print(f"::add-mask::{value}")
#     with open(os.environ["GITHUB_ENV"], "a") as fh:
#         fh.write(f"{key}={value}\n")
# ------------------------------------------------------------------------------
# =============================================================================


# -------- Demo fallback bundle (used when DEMO_TEAM_BUNDLE_JSON is unset) -----
FALLBACK_TEAM_BUNDLE = {
    "DEV_API_URL":          "https://jsonplaceholder.typicode.com",
    "OPENAPI_PATH":         "/openapi_seed.json",
    "TEST_API_KEY":         "demo-api-key",
    "API_KEY_HEADER":       "X-Demo-Api-Key",
    "POSTMAN_API_KEY":      "PMAK-demo-postman-api-key-placeholder",
    "POSTMAN_WORKSPACE_ID": "00000000-0000-0000-0000-000000000000",
}

NON_SENSITIVE = {"DEV_API_URL", "OPENAPI_PATH", "API_KEY_HEADER", "POSTMAN_WORKSPACE_ID"}


def emit(name: str, value: str) -> None:
    """Write name=value to $GITHUB_ENV (masking sensitive values in logs)."""
    gh_env = os.environ.get("GITHUB_ENV")
    if not gh_env:
        return
    if name not in NON_SENSITIVE:
        print(f"::add-mask::{value}")
    with open(gh_env, "a") as fh:
        fh.write(f"{name}={value}\n")
    marker = f" = {value}" if name in NON_SENSITIVE else " (masked)"
    print(f"  exported {name}{marker}")


def load_demo_bundle() -> tuple[dict, str]:
    """Return (bundle_dict, source_label). Prefers the DEMO_TEAM_BUNDLE_JSON
    secret over the hardcoded fallback so a repo owner can override values
    without editing the script."""
    raw = os.environ.get("DEMO_TEAM_BUNDLE_JSON", "").strip()
    if raw:
        try:
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("expected a JSON object")
            return data, "DEMO_TEAM_BUNDLE_JSON secret"
        except Exception as exc:
            print(f"::warning::DEMO_TEAM_BUNDLE_JSON is not valid JSON ({exc}); using fallback")
    return dict(FALLBACK_TEAM_BUNDLE), "hardcoded fallback"


def main() -> int:
    bundle_name = os.environ.get("CENTRIFY_BUNDLE_NAME", "jsonplaceholder-qa-bundle")
    print("=" * 72)
    print("STAGE: Fetch team bundle from Centrify vault")
    print("=" * 72)
    print()
    print(f"  bundle_name: {bundle_name!r}")
    print()
    print("Real implementation (see the commented block at the top of this file):")
    print("  1. POST /oauth2/token/<app-id>            client-credentials grant")
    print("  2. POST /Redrock/query                    resolve bundle name -> secret ID")
    print("  3. POST /ServerManage/RetrieveSecretContents   pull the secret payload")
    print("  4. json.loads the payload and export every key into $GITHUB_ENV")
    print()
    print("DEMO MODE: skipping the vault round-trip.")
    bundle, source = load_demo_bundle()
    print(f"  bundle source: {source}")
    print(f"  bundle keys:   {sorted(bundle.keys())}")
    print()
    for key, value in bundle.items():
        emit(key, str(value))
    print()
    print("[OK] Team bundle stage complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
