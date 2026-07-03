# post-deploy-qa-demo

Public replica of a pattern from an AI-augmented CI/CD platform I built
for **Procter & Gamble's Automation team**. This repo demonstrates the
shape of the pipeline and the multi-cloud secrets split without
reproducing any P&G-confidential identifiers (product names, secret
names, tool names, model names).

Author: **Amen Bouteraa**.

## What this demo shows

A reusable GitHub Actions workflow (`.github/workflows/qa-agent-reusable.yml`)
that runs after a service is deployed and:

1. Fernet-decrypts a team's Centrify credentials from repo-scoped
   encrypted blobs using an org-scoped decryption key (defense-in-depth
   against single-repo secret compromise).
2. Fetches the team's **team bundle** from **Centrify** (per-team target
   URL, API key, Postman workspace, etc.).
3. Fetches the shared **platform bundle** from **Azure Key Vault** (LLM
   gateway URL, model name, AAD client for the LLM, email webhook).
4. Prepares an auth header per the caller's declared strategy
   (`none`, `api-key`, `oauth-client-credentials`, `service-credentials`,
   `custom`).
5. Fetches the deployed service's OpenAPI spec.
6. Generates a Postman collection from the spec + PR context via an
   LLM chat-completions call.
7. Runs the generated collection with **Newman** against the deployed
   service.
8. Produces an HTML summary + Job Summary, upserts the collection back
   to the team's Postman workspace, dispatches an email via a Logic App
   webhook, uploads all artifacts on `always()`.

An example caller workflow (`.github/workflows/qa-agent-caller-example.yml`)
lets anyone launch the pipeline from the Actions tab.

## The multi-cloud secrets split

The interesting part of this pattern — the reason it is worth extracting
into a demo — is where each class of secret lives:

| Bundle              | Provider          | Rotation cadence   | Purpose                                              |
| ------------------- | ----------------- | ------------------ | ---------------------------------------------------- |
| **Team bundle**     | Centrify          | Per team, per env  | Target URL, API key, Postman workspace, SP creds     |
| **Platform bundle** | Azure Key Vault   | Central, one-shot  | LLM gateway URL, model, AAD client, email webhook    |

Centralizing platform secrets in Key Vault means one rotation event
serves every consuming team; teams do not each carry a copy of the
platform LLM credentials in their own repo secrets. Team-specific
Centrify bundles remain the team's own concern.

## What is real vs. simulated in this demo

Everything that can be real, is real:

- **Newman** actually runs — against
  [`https://jsonplaceholder.typicode.com`](https://jsonplaceholder.typicode.com) —
  with `continue-on-error: true`. The 5 requests, assertions, HTML report,
  and JSON parsing are the real thing.
- **The generated Postman collection is deterministic** in this demo (5
  requests targeting jsonplaceholder). In production the equivalent JSON
  is produced by an LLM call.
- **Every mocked external call keeps the REAL production HTTP flow** as
  a commented block at the top of the Python file — endpoint URLs, headers,
  bodies, response parsing. Anyone reading the repo sees exactly what the
  real integrations look like.
- **The demo runs with ZERO secrets configured.** Every "vault fetch" reads
  a GitHub Actions secret if one is set, otherwise falls back to a
  hardcoded placeholder.

The `.github/workflows/qa-agent-reusable.yml` file also opens with a
15-second banner that names the source project explicitly, so anyone
watching the log knows what they are looking at.

## Optional repo secrets

The demo runs without any of these. Configure them under
**Settings → Secrets and variables → Actions** to override the hardcoded
fallbacks with your own placeholder values:

| Secret                        | Consumed by                            | Shape                                                  |
| ----------------------------- | -------------------------------------- | ------------------------------------------------------ |
| `DEMO_CENTRIFY_CREDS_JSON`    | Fernet-decrypt step in the workflow    | `{"CENTRIFY_USERNAME": "...", "CENTRIFY_PASSWORD": "..."}` |
| `DEMO_TEAM_BUNDLE_JSON`       | `fetch_centrify_team_bundle.py`        | JSON object: `DEV_API_URL`, `OPENAPI_PATH`, `TEST_API_KEY`, `API_KEY_HEADER`, `POSTMAN_API_KEY`, `POSTMAN_WORKSPACE_ID` |
| `DEMO_PLATFORM_BUNDLE_JSON`   | `fetch_azure_platform_bundle.py`       | JSON object: `GENAI_BASE_URL`, `GENAI_MODEL`, `GENAI_CLIENT_ID`, `GENAI_CLIENT_SECRET`, `LOGIC_APP_EMAIL_WEBHOOK_URL` |

## How to inspect a run

Every past run of this pipeline is public. Anyone can read the full log and
download the produced artifacts without a GitHub account.

1. Open the [Actions tab](../../actions).
2. Select **"Post-Deploy QA Agent — Example Caller"** in the left sidebar.
3. Click the most recent green run at the top of the list.
4. Read any step to follow the flow — the 15-second DEMO banner, the
   simulated Centrify + Azure Key Vault fetches, the real Newman execution
   against `https://jsonplaceholder.typicode.com`, the summary output, and
   the drift-hash metadata.
5. Scroll to the **Artifacts** panel and download `qa-agent-run-<n>` to
   inspect the generated Postman collection, Newman HTML/JSON reports, and
   the run summary HTML.

Triggering a fresh run manually requires write access to this repository —
which by GitHub's security policy is limited to me. If you would like to see
a fresh execution, open an issue or reach out and I will kick one off.

## Repository layout

```
post-deploy-qa-demo/
├── qa/
│   ├── scripts/
│   │   ├── fetch_centrify_team_bundle.py    real Centrify flow (commented) + demo path
│   │   ├── fetch_azure_platform_bundle.py   real Azure KV flow (commented) + demo path
│   │   ├── prepare_auth_header.py           AUTH_TYPE-driven strategy switcher
│   │   ├── fetch_openapi.py                 spec seeding (jsonplaceholder has no spec)
│   │   ├── generate_tests.py                real LLM POST (commented) + deterministic demo
│   │   ├── summarize_newman.py              real Newman JSON parsing + HTML/Job Summary
│   │   ├── upload_to_postman.py             real Postman PUT/POST (commented) + demo skip
│   │   └── send_email.py                    real Logic App POST (commented) + demo skip
│   ├── artifacts/openapi_seed.json          checked-in OpenAPI fixture
│   ├── requirements.txt
│   └── package.json
└── .github/workflows/
    ├── qa-agent-caller-example.yml          workflow_dispatch entrypoint
    └── qa-agent-reusable.yml                workflow_call pipeline (banner + orchestration)
```

## Companion demo

This repo is one of two. Its companion is a **pre-merge** variant of the
same pattern (PR comment + report link on every pull request). This one
is the **post-deploy** variant (runs after a deployment, emails a summary,
upserts to Postman). Both share the same reusable-workflow shape and the
same multi-cloud secrets split.
