"""Push the generated collection to the team's Postman workspace.

In production this step upserts the generated collection into the team's
Postman workspace so a human can open the same collection Newman just ran
and re-run individual requests interactively.
"""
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
# api_key      = os.environ["POSTMAN_API_KEY"]
# workspace_id = os.environ["POSTMAN_WORKSPACE_ID"]
# collection   = json.loads(Path("qa/collections/generated.postman_collection.json").read_text())
#
# headers = {"X-API-Key": api_key, "Content-Type": "application/json"}
# name    = collection["info"]["name"]
#
# # ---- Step 1: Does a collection with this name already exist? ----------------
# list_resp = requests.get(
#     "https://api.getpostman.com/collections",
#     params={"workspace": workspace_id},
#     headers=headers,
#     timeout=30,
# )
# list_resp.raise_for_status()
# existing = next(
#     (c for c in list_resp.json().get("collections", []) if c.get("name") == name),
#     None,
# )
#
# # ---- Step 2: PUT to upsert, POST to create ----------------------------------
# if existing:
#     put_resp = requests.put(
#         f"https://api.getpostman.com/collections/{existing['uid']}",
#         headers=headers,
#         data=json.dumps({"collection": collection}),
#         timeout=60,
#     )
#     put_resp.raise_for_status()
#     result = put_resp.json()
# else:
#     post_resp = requests.post(
#         "https://api.getpostman.com/collections",
#         params={"workspace": workspace_id},
#         headers=headers,
#         data=json.dumps({"collection": collection}),
#         timeout=60,
#     )
#     post_resp.raise_for_status()
#     result = post_resp.json()
#
# print(f"Postman collection uid: {result['collection']['uid']}")
# =============================================================================


def main() -> int:
    print("=" * 72)
    print("STAGE: Push generated collection to Postman workspace")
    print("=" * 72)
    print()

    key       = os.environ.get("POSTMAN_API_KEY", "")
    workspace = os.environ.get("POSTMAN_WORKSPACE_ID", "")
    coll_path = Path("qa/collections/generated.postman_collection.json")

    print("Real implementation (see the commented block at the top of this file):")
    print("  1. GET  https://api.getpostman.com/collections?workspace=<id>   list existing")
    print("  2. PUT  https://api.getpostman.com/collections/<uid>            upsert if it exists")
    print("     POST https://api.getpostman.com/collections?workspace=<id>   create if it does not")
    print("     Header:  X-API-Key: <postman api key>")
    print("     Body:    {\"collection\": <postman v2.1 collection json>}")
    print()

    if not coll_path.exists():
        print(f"::warning::{coll_path} not found — skipping sync")
        return 0

    if not key or key.startswith("PMAK-demo-") or not workspace or workspace.startswith("0000"):
        print("DEMO MODE: POSTMAN_API_KEY / POSTMAN_WORKSPACE_ID are placeholders — skipping the real PUT.")
        print(f"  Would upload:   {coll_path} ({coll_path.stat().st_size} bytes)")
        print(f"  Workspace ID:   {workspace or '(unset)'}")
        print(f"  Post-sync URL:  https://go.postman.co/workspace/{workspace or '<workspace-uuid>'}")
        print()
        print("[OK] Postman sync stage complete (demo skip).")
        return 0

    # If a real key + workspace are configured in the repo, the real PUT/POST
    # in the commented block above would run here. Kept as a hard demo skip so
    # this public repo cannot accidentally mutate someone's live workspace.
    print("::warning::Real Postman credentials detected but the demo will not mutate a live workspace.")
    print("            Uncomment the block at the top of this file to enable real sync.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
