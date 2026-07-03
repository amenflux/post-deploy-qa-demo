"""Send the HTML summary as an email via a Logic App webhook.

Production posts the summary payload to a Logic App HTTP-trigger URL
pulled from the platform bundle; the Logic App forwards the message to
O365 with the requested recipients.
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
# webhook = os.environ["LOGIC_APP_EMAIL_WEBHOOK_URL"]
# payload = {
#     "subject": f"QA Agent — {os.environ.get('ENVIRONMENT_NAME', 'dev')} run summary",
#     "to":      os.environ.get("NOTIFY_EMAILS", ""),
#     "cc":      os.environ.get("NOTIFY_CC", ""),
#     "body_html": Path("reports/report_summary.html").read_text(),
# }
# resp = requests.post(
#     webhook,
#     json=payload,
#     headers={"Content-Type": "application/json"},
#     timeout=30,
# )
# resp.raise_for_status()
# print(f"Logic App accepted the email dispatch (HTTP {resp.status_code}).")
# =============================================================================


def main() -> int:
    print("=" * 72)
    print("STAGE: Send email notification")
    print("=" * 72)
    print()
    to      = os.environ.get("NOTIFY_EMAILS", "").strip()
    cc      = os.environ.get("NOTIFY_CC", "").strip()
    webhook = os.environ.get("LOGIC_APP_EMAIL_WEBHOOK_URL", "")
    summary = Path("reports/report_summary.html")

    if not to:
        print("  NOTIFY_EMAILS is empty — caller opted out of email. Skipping.")
        return 0
    if not summary.exists():
        print(f"::warning::{summary} not found — cannot send email")
        return 0
    if not webhook:
        print("::warning::LOGIC_APP_EMAIL_WEBHOOK_URL not in platform bundle — cannot dispatch")
        return 0

    print("Real implementation (see the commented block at the top of this file):")
    print(f"  POST {webhook}")
    print( "    Content-Type: application/json")
    print( "    body: {")
    print(f"      \"subject\":   \"QA Agent — {os.environ.get('ENVIRONMENT_NAME', 'dev')} run summary\",")
    print(f"      \"to\":        {json.dumps(to)},")
    print(f"      \"cc\":        {json.dumps(cc or '')},")
    print(f"      \"body_html\": <{summary.stat().st_size} bytes from {summary}>")
    print( "    }")
    print()
    if webhook.startswith("https://demo-") or "example.com" in webhook:
        print("DEMO MODE: webhook is a placeholder — skipping the real POST.")
    else:
        print("::warning::Real webhook detected but the demo does not dispatch email.")
        print("            Uncomment the block at the top of this file to enable real sending.")
    print()
    print("[OK] Email notification stage complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
