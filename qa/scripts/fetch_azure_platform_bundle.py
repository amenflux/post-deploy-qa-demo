"""Platform-secrets bundle fetch — Azure Key Vault.

Team credentials live in Centrify (see fetch_centrify_team_bundle.py).
Platform-wide credentials — the LLM gateway base URL, the deployed model
name, an AAD client for the gateway, and the Logic App webhook the email
step posts to — are centralized in Azure Key Vault so a single rotation
serves every consuming team.

In production the runner acquires an AAD access token via GitHub OIDC
workload identity federation (preferred) or a client-credentials fallback,
then GETs each secret from the Key Vault REST API and exports its `.value`
into $GITHUB_ENV.

Public demo behaviour: the vault call is skipped. The bundle is read from
the DEMO_PLATFORM_BUNDLE_JSON environment variable (populated from a
GitHub Actions secret in the workflow), and if that is not set a hardcoded
placeholder bundle is returned so the LLM-generation step still has usable
env values.
"""
import json
import os
import sys

# =============================================================================
# REAL PRODUCTION IMPLEMENTATION (kept for reference — NOT executed in the demo)
# =============================================================================
#
# import requests
#
# VAULT_NAME   = os.environ["AZURE_KEY_VAULT_NAME"]
# TENANT_ID    = os.environ["AZURE_TENANT_ID"]
# BUNDLE_KEYS  = [
#     "GENAI_BASE_URL",
#     "GENAI_MODEL",
#     "GENAI_CLIENT_ID",
#     "GENAI_CLIENT_SECRET",
#     "LOGIC_APP_EMAIL_WEBHOOK_URL",
# ]
#
# # ---- Step 1: Acquire an AAD access token ------------------------------------
# # Preferred path: GitHub OIDC workload identity federation. GitHub Actions
# # mints a short-lived id_token via ACTIONS_ID_TOKEN_REQUEST_URL, which is
# # exchanged with Entra ID for an access token — no long-lived secrets on
# # the runner.
# oidc_url = os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"]
# oidc_tok = os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]
# id_token_resp = requests.get(
#     oidc_url,
#     params={"audience": "api://AzureADTokenExchange"},
#     headers={"Authorization": f"Bearer {oidc_tok}"},
#     timeout=30,
# )
# id_token_resp.raise_for_status()
# github_id_token = id_token_resp.json()["value"]
#
# token_resp = requests.post(
#     f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token",
#     data={
#         "grant_type":            "client_credentials",
#         "client_id":             os.environ["AZURE_CLIENT_ID"],
#         "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
#         "client_assertion":      github_id_token,
#         "scope":                 "https://vault.azure.net/.default",
#     },
#     timeout=30,
# )
# # Fallback path (no OIDC configured): plain client-credentials with a
# # service-principal client secret sourced from a repo secret.
# #
# # token_resp = requests.post(
# #     f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token",
# #     data={
# #         "grant_type":    "client_credentials",
# #         "client_id":     os.environ["AZURE_CLIENT_ID"],
# #         "client_secret": os.environ["AZURE_CLIENT_SECRET"],
# #         "scope":         "https://vault.azure.net/.default",
# #     },
# #     timeout=30,
# # )
# token_resp.raise_for_status()
# access_token = token_resp.json()["access_token"]
#
# # ---- Step 2: GET each secret from Key Vault ---------------------------------
# bundle = {}
# for key in BUNDLE_KEYS:
#     kv_resp = requests.get(
#         f"https://{VAULT_NAME}.vault.azure.net/secrets/{key}",
#         params={"api-version": "7.4"},
#         headers={"Authorization": f"Bearer {access_token}"},
#         timeout=30,
#     )
#     kv_resp.raise_for_status()
#     # Key Vault stores everything as a string; multi-value secrets are stored
#     # as a JSON string that must be parsed with json.loads.
#     raw_value = kv_resp.json()["value"]
#     try:
#         bundle[key] = json.loads(raw_value)
#     except (TypeError, ValueError):
#         bundle[key] = raw_value
#
# for key, value in bundle.items():
#     if key not in NON_SENSITIVE:
#         print(f"::add-mask::{value}")
#     with open(os.environ["GITHUB_ENV"], "a") as fh:
#         fh.write(f"{key}={value}\n")
# =============================================================================


# -------- Demo fallback bundle (used when DEMO_PLATFORM_BUNDLE_JSON is unset) -
FALLBACK_PLATFORM_BUNDLE = {
    "GENAI_BASE_URL":              "https://demo-corp-ai-gateway.example.com",
    "GENAI_MODEL":                 "corp-model-2026",
    "GENAI_CLIENT_ID":             "00000000-0000-0000-0000-000000000000",
    "GENAI_CLIENT_SECRET":         "demo-aad-client-secret-placeholder",
    "LOGIC_APP_EMAIL_WEBHOOK_URL": "https://demo-logic-app.example.com/workflows/demo/triggers/manual/invoke",
}

NON_SENSITIVE = {"GENAI_BASE_URL", "GENAI_MODEL"}


def emit(name: str, value: str) -> None:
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
    raw = os.environ.get("DEMO_PLATFORM_BUNDLE_JSON", "").strip()
    if raw:
        try:
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("expected a JSON object")
            return data, "DEMO_PLATFORM_BUNDLE_JSON secret"
        except Exception as exc:
            print(f"::warning::DEMO_PLATFORM_BUNDLE_JSON is not valid JSON ({exc}); using fallback")
    return dict(FALLBACK_PLATFORM_BUNDLE), "hardcoded fallback"


def main() -> int:
    vault = os.environ.get("AZURE_KEY_VAULT_NAME", "demo-platform-kv")
    print("=" * 72)
    print("STAGE: Fetch platform LLM bundle from Azure Key Vault")
    print("=" * 72)
    print()
    print(f"  vault: https://{vault}.vault.azure.net/")
    print()
    print("Real implementation (see the commented block at the top of this file):")
    print("  1. Exchange GitHub's OIDC id_token for an AAD access token (or fall")
    print("     back to a client-credentials grant with a repo-secret client secret)")
    print("  2. GET https://<vault>.vault.azure.net/secrets/<name>?api-version=7.4")
    print("     for each platform key")
    print("  3. json.loads the response body's `.value` field and export into $GITHUB_ENV")
    print()
    print("Centralizing platform secrets in Azure Key Vault means one rotation event")
    print("serves every consuming team; individual teams do not each carry a copy of")
    print("the platform LLM credentials in their own repo secrets.")
    print()
    print("DEMO MODE: skipping the vault round-trip.")
    bundle, source = load_demo_bundle()
    print(f"  bundle source: {source}")
    print(f"  bundle keys:   {sorted(bundle.keys())}")
    print()
    for key, value in bundle.items():
        emit(key, str(value))
    print()
    print("[OK] Platform bundle stage complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
