"""Generate a Postman collection targeting the deployed service.

In production the collection is produced by POSTing the deployed service's
OpenAPI spec + the merged PR's context (title, body, diff) to a chat-completions
endpoint on a corporate LLM gateway; the model returns a Postman Collection
v2.1 JSON object, which is parsed and written to disk. Drift hashes are
emitted so successive runs can be compared.

For the public demo the LLM call is skipped and a deterministic collection
of 5 requests against jsonplaceholder.typicode.com is built directly from
the spec. Same output contract (drift hashes, tokens, model name) so the
downstream summary step is identical.
"""
import hashlib
import json
import os
import sys
from pathlib import Path


# =============================================================================
# REAL PRODUCTION IMPLEMENTATION (kept for reference — NOT executed in the demo)
# =============================================================================
#
# import requests
#
# SYSTEM_PROMPT = (
#     "You are a Senior Automation QA engineer generating a Postman regression "
#     "collection for a deployed API. Return ONLY a valid Postman Collection "
#     "v2.1 JSON object — no prose, no markdown fences. Use {{base_url}} for "
#     "the host in every request URL. Attach Authorization: {{auth_header}} "
#     "on endpoints that require it. Cover happy paths, auth-boundary tests, "
#     "and negative tests for each required field."
# )
#
# def build_user_prompt(spec: str, pr_title: str, pr_body: str, pr_diff: str) -> str:
#     pr_ctx = ""
#     if pr_title.strip() or pr_diff.strip():
#         pr_ctx = (
#             f"PR CONTEXT FOR THIS RUN:\n\n"
#             f"Title: {pr_title.strip() or '(none)'}\n\n"
#             f"Description:\n{pr_body.strip() or '(none)'}\n\n"
#             f"Diff:\n---\n{pr_diff if pr_diff.strip() else '(empty)'}\n---\n\n"
#         )
#     return (
#         f"{pr_ctx}Generate a Postman Collection v2.1 JSON that regression-tests "
#         f"the deployed API.\n\nOpenAPI spec:\n---\n{spec}\n---\n\n"
#         f"Output ONLY the Postman Collection JSON, nothing else."
#     )
#
# genai_base_url = os.environ["GENAI_BASE_URL"].rstrip("/")
# genai_model    = os.environ["GENAI_MODEL"]
# access_token   = os.environ["GENAI_ACCESS_TOKEN"]  # obtained via client-credentials earlier
#
# url = (
#     f"{genai_base_url}/openai/deployments/{genai_model}"
#     f"/chat/completions?api-version=2024-02-15-preview"
# )
# resp = requests.post(
#     url,
#     headers={
#         "Authorization": f"Bearer {access_token}",
#         "Content-Type":  "application/json",
#     },
#     json={
#         "model": genai_model,
#         "messages": [
#             {"role": "system", "content": SYSTEM_PROMPT},
#             {"role": "user",   "content": build_user_prompt(spec, pr_title, pr_body, pr_diff)},
#         ],
#         "temperature":     0.2,
#         "max_tokens":      2500,
#         "response_format": {"type": "json_object"},
#     },
#     timeout=600,
# )
# resp.raise_for_status()
# payload = resp.json()
# collection = json.loads(payload["choices"][0]["message"]["content"])
# usage = payload.get("usage", {})
# total_tokens = usage.get("total_tokens", 0)
# =============================================================================


DEMO_TARGET_BASE = "https://jsonplaceholder.typicode.com"


def _req(name: str, method: str, path: str, expected: int, extra_tests: list[str] | None = None) -> dict:
    """Build one Postman v2.1 request item with a matching test script."""
    tests = [
        f"pm.test('{name} returns {expected}', function () {{",
        f"    pm.response.to.have.status({expected});",
        "});",
    ]
    if extra_tests:
        tests.extend(extra_tests)
    return {
        "name": name,
        "request": {
            "method": method,
            "header": [
                {"key": "Content-Type", "value": "application/json"},
                {"key": "{{auth_header_name}}", "value": "{{auth_header_value}}"},
            ],
            "url": {
                "raw":  "{{base_url}}" + path,
                "host": ["{{base_url}}"],
                "path": [p for p in path.strip("/").split("/") if p],
            },
        },
        "event": [{
            "listen": "test",
            "script": {"type": "text/javascript", "exec": tests},
        }],
    }


def build_deterministic_collection(spec: dict) -> dict:
    """Return a Postman v2.1 collection covering 5 jsonplaceholder endpoints.

    Same 5 requests every run so the demo has stable pass/fail output and
    the COLLECTION_HASH is reproducible."""
    items = [
        _req(
            "GET /posts — list posts",
            "GET", "/posts", 200,
            extra_tests=[
                "pm.test('response body is an array', function () {",
                "    const body = pm.response.json();",
                "    pm.expect(body).to.be.an('array');",
                "});",
            ],
        ),
        _req(
            "GET /posts/1 — happy path",
            "GET", "/posts/1", 200,
            extra_tests=[
                "pm.test('post id is 1', function () {",
                "    const body = pm.response.json();",
                "    pm.expect(body).to.have.property('id', 1);",
                "});",
            ],
        ),
        _req(
            "GET /posts/999999 — negative (not found)",
            "GET", "/posts/999999", 404,
        ),
        _req(
            "GET /users — list users",
            "GET", "/users", 200,
            extra_tests=[
                "pm.test('response body is an array', function () {",
                "    const body = pm.response.json();",
                "    pm.expect(body).to.be.an('array');",
                "});",
            ],
        ),
        _req(
            "GET /users/1 — happy path",
            "GET", "/users/1", 200,
            extra_tests=[
                "pm.test('user has email field', function () {",
                "    const body = pm.response.json();",
                "    pm.expect(body).to.have.property('email');",
                "});",
            ],
        ),
    ]
    return {
        "info": {
            "name": "JSONPlaceholder — Generated Regression",
            "_postman_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
            "description": "Deterministic demo collection generated by the QA Agent demo pipeline. "
                           "In production the equivalent JSON is produced by an LLM call — see the "
                           "commented block at the top of generate_tests.py.",
        },
        "item": items,
    }


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def emit_env(name: str, value: str) -> None:
    gh_env = os.environ.get("GITHUB_ENV")
    if not gh_env:
        return
    with open(gh_env, "a") as fh:
        fh.write(f"{name}={value}\n")


def main() -> int:
    print("=" * 72)
    print("STAGE: Generate Postman collection via LLM")
    print("=" * 72)
    print()
    print("Real implementation (see the commented block at the top of this file):")
    print(f"  POST {os.environ.get('GENAI_BASE_URL', '<gateway>')}"
          f"/openai/deployments/{os.environ.get('GENAI_MODEL', '<model>')}"
          "/chat/completions?api-version=2024-02-15-preview")
    print("  headers: Authorization: Bearer <token>, Content-Type: application/json")
    print("  body:    system + user messages, response_format=json_object, max_tokens=2500")
    print("  parse:   choices[0].message.content -> json.loads -> Postman collection")
    print()
    print("DEMO MODE: building a deterministic 5-request collection from the spec.")
    print()

    spec_path = Path("qa/artifacts/openapi.json")
    if not spec_path.exists():
        print(f"::error::OpenAPI spec missing at {spec_path}", file=sys.stderr)
        return 1
    spec_bytes = spec_path.read_bytes()
    spec = json.loads(spec_bytes)

    collection = build_deterministic_collection(spec)

    out = Path("qa/collections/generated.postman_collection.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    canonical = json.dumps(collection, sort_keys=True, separators=(",", ":"))
    payload = json.dumps(collection, indent=2)
    out.write_text(payload)

    input_hash      = sha256_hex(spec_bytes)
    prompt_hash     = sha256_hex(b"demo-deterministic-prompt-v1")
    collection_hash = sha256_hex(canonical.encode())

    model_used = os.environ.get("GENAI_MODEL", "corp-model-2026")
    total_tokens = "0"   # deterministic path does not consume tokens

    print(f"  written:         {out} ({len(collection['item'])} requests)")
    print(f"  INPUT_HASH       = {input_hash}")
    print(f"  PROMPT_HASH      = {prompt_hash}")
    print(f"  COLLECTION_HASH  = {collection_hash}")
    print(f"  GENAI_MODEL_USED = {model_used}")
    print(f"  LLM_TOTAL_TOKENS = {total_tokens}")

    emit_env("INPUT_HASH", input_hash)
    emit_env("PROMPT_HASH", prompt_hash)
    emit_env("COLLECTION_HASH", collection_hash)
    emit_env("GENAI_MODEL_USED", model_used)
    emit_env("LLM_TOTAL_TOKENS", total_tokens)

    print()
    print("[OK] Collection generation stage complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
