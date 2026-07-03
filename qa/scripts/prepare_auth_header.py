"""AUTH_TYPE-driven auth-header strategy switcher.

Produces AUTH_HEADER (exported to $GITHUB_ENV) so downstream Newman steps
consume a single stable variable regardless of the caller's declared strategy.

Supported AUTH_TYPE values:
  none                       no auth header (public endpoints)
  api-key                    static API key in a header — RUNS FOR REAL against
                             the demo target; uses TEST_API_KEY from the bundle
  oauth-client-credentials   OAuth2 client-credentials grant to obtain a bearer;
                             real code shown as a commented block, demo emits
                             a placeholder Bearer
  service-credentials        POST creds to the service's /login endpoint to
                             obtain a bearer; real code shown as a commented
                             block, demo emits a placeholder Bearer
  custom                     shells to CUSTOM_AUTH_SCRIPT_PATH (real behaviour)
"""
import os
import subprocess
import sys


def emit(name: str, value: str, mask: bool = True) -> None:
    gh_env = os.environ.get("GITHUB_ENV")
    if not gh_env:
        return
    if mask and value:
        print(f"::add-mask::{value}")
    with open(gh_env, "a") as fh:
        fh.write(f"{name}={value}\n")


def strategy_none() -> str:
    print("  strategy: none")
    return ""


def strategy_api_key() -> str:
    """Real API-key path — reads the header name + secret value from the
    team bundle populated by fetch_centrify_team_bundle.py. This one path
    runs unchanged in the demo because the demo target accepts (and ignores)
    any header value."""
    header = os.environ.get("API_KEY_HEADER", "X-API-Key")
    key = os.environ.get("TEST_API_KEY", "")
    if not key:
        print("::warning::TEST_API_KEY empty; downstream Newman will send an empty value")
    print(f"  strategy: api-key ({header}: <masked>)")
    return f"{header}: {key}"


def strategy_service_credentials() -> str:
    """Service-credentials — POST client_id/client_secret to <base>/login,
    receive a bearer, wrap it in an Authorization header."""
    # =========================================================================
    # REAL PRODUCTION IMPLEMENTATION (kept for reference — not executed in demo)
    # =========================================================================
    #
    # import requests
    #
    # base_url  = os.environ["DEV_API_URL"].rstrip("/")
    # login_path = os.environ.get("LOGIN_PATH", "/login")
    # client_id = os.environ["TEST_SP_CLIENT_ID"]
    # client_secret = os.environ["TEST_SP_CLIENT_SECRET"]
    #
    # resp = requests.post(
    #     f"{base_url}{login_path}",
    #     json={"client_id": client_id, "client_secret": client_secret},
    #     timeout=30,
    # )
    # resp.raise_for_status()
    # body = resp.json()
    # # Token may live at top level (OAuth2 standard) or nested under "data"
    # # for services that wrap responses in status/data/message envelopes.
    # token = (
    #     body.get("access_token")
    #     or (body.get("data") or {}).get("access_token")
    #     or body.get("token")
    # )
    # if not token:
    #     raise RuntimeError(f"Login 200 but no token in body: {body}")
    # return f"Authorization: Bearer {token}"
    # =========================================================================
    print("  strategy: service-credentials")
    print("  DEMO MODE: skipping the /login POST (public target); emitting placeholder bearer")
    return "Authorization: Bearer demo-service-credentials-bearer"


def strategy_oauth_client_credentials() -> str:
    """OAuth2 client-credentials — POST to the AAD token endpoint, receive
    a bearer, wrap it in an Authorization header. Defaults to commercial
    Azure AD; a team can override OAUTH_TOKEN_URL for non-Azure providers
    (Okta, Auth0) or non-commercial Azure clouds (US Gov, China)."""
    # =========================================================================
    # REAL PRODUCTION IMPLEMENTATION (kept for reference — not executed in demo)
    # =========================================================================
    #
    # import requests
    #
    # client_id     = os.environ["TEST_SP_CLIENT_ID"]
    # client_secret = os.environ["TEST_SP_CLIENT_SECRET"]
    # scope         = os.environ["AAD_SCOPE"]
    # token_url     = os.environ.get("OAUTH_TOKEN_URL", "").strip()
    # if not token_url:
    #     tenant = os.environ["AAD_TENANT_ID"]
    #     token_url = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
    #
    # resp = requests.post(
    #     token_url,
    #     data={
    #         "grant_type":    "client_credentials",
    #         "client_id":     client_id,
    #         "client_secret": client_secret,
    #         "scope":         scope,
    #     },
    #     timeout=30,
    # )
    # resp.raise_for_status()
    # token = resp.json()["access_token"]
    # return f"Authorization: Bearer {token}"
    # =========================================================================
    print("  strategy: oauth-client-credentials")
    print("  DEMO MODE: skipping the AAD token exchange; emitting placeholder bearer")
    return "Authorization: Bearer demo-oauth-client-credentials-bearer"


def strategy_custom() -> str:
    """Team-supplied script prints an auth header to stdout — real behaviour."""
    path = os.environ.get("CUSTOM_AUTH_SCRIPT_PATH", "").strip()
    if not path:
        print("::error::AUTH_TYPE=custom requires CUSTOM_AUTH_SCRIPT_PATH")
        sys.exit(1)
    if not os.path.exists(path):
        print(f"::error::custom auth script not found: {path}")
        sys.exit(1)
    print(f"  strategy: custom -> {path}")
    result = subprocess.run(["bash", path], capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        print(f"::error::custom auth script failed: {result.stderr.strip()}")
        sys.exit(1)
    header = result.stdout.strip()
    if not header:
        print("::error::custom auth script produced empty output")
        sys.exit(1)
    return header


STRATEGIES = {
    "none":                     strategy_none,
    "api-key":                  strategy_api_key,
    "oauth-client-credentials": strategy_oauth_client_credentials,
    "service-credentials":      strategy_service_credentials,
    "custom":                   strategy_custom,
}


def main() -> int:
    auth_type = os.environ.get("AUTH_TYPE", "").strip().lower()
    print("=" * 72)
    print("STAGE: Prepare AUTH_HEADER")
    print("=" * 72)
    print()
    if auth_type not in STRATEGIES:
        print(f"::error::Unknown AUTH_TYPE={auth_type!r} (valid: {sorted(STRATEGIES)})")
        return 1
    header = STRATEGIES[auth_type]()
    emit("AUTH_HEADER", header, mask=bool(header))
    print()
    print("[OK] AUTH_HEADER exported.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
