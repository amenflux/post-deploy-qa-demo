"""Parse Newman's JSON report into a human-readable HTML summary + Job Summary."""
import json
import os
import sys
from pathlib import Path


HTML_TEMPLATE = """<!DOCTYPE html><html><head><meta charset="utf-8">
<title>QA Agent Run Summary</title>
<style>
body {{ font-family: -apple-system, Segoe UI, sans-serif; max-width: 900px; margin: 40px auto; padding: 0 24px; color: #1f2328; line-height: 1.5; }}
h1, h2 {{ border-bottom: 1px solid #d0d7de; padding-bottom: 6px; }}
.pass {{ color: #1a7f37; font-weight: 600; }}
.fail {{ color: #cf222e; font-weight: 600; }}
table {{ border-collapse: collapse; width: 100%; margin: 12px 0; }}
th, td {{ padding: 8px 12px; text-align: left; border-bottom: 1px solid #d8dee4; }}
th {{ background: #f6f8fa; }}
code {{ background: #f6f8fa; padding: 1px 5px; border-radius: 4px; font-size: 0.9em; }}
</style></head><body>
<h1>QA Agent — Run Summary</h1>
<p><strong>Environment:</strong> <code>{env}</code> &nbsp;·&nbsp;
   <strong>Base URL:</strong> <code>{base}</code></p>
<h2>Result</h2>
<p>Total requests: <strong>{total}</strong> &nbsp;·&nbsp;
   <span class="pass">Passed: {passed}</span> &nbsp;·&nbsp;
   <span class="fail">Failed: {failed}</span></p>
<h2>Assertions</h2>
<table><thead><tr><th>Request</th><th>Assertion</th><th>Status</th></tr></thead>
<tbody>{rows}</tbody></table>
<h2>Metadata</h2>
<table><tbody>
<tr><td>Model used</td><td><code>{model}</code></td></tr>
<tr><td>LLM tokens (total)</td><td><code>{tokens}</code></td></tr>
<tr><td>Collection hash</td><td><code>{coll_hash}</code></td></tr>
</tbody></table>
</body></html>"""


def main() -> int:
    print("=" * 72)
    print("STAGE: Summarize Newman results")
    print("=" * 72)
    print()
    report = Path("reports/report.json")
    if not report.exists():
        print(f"::warning::{report} not found — skipping summary")
        return 0

    data = json.loads(report.read_text())
    executions = data.get("run", {}).get("executions", [])
    failures = data.get("run", {}).get("failures", [])
    total = data.get("run", {}).get("stats", {}).get("requests", {}).get("total", 0)
    failed_count = data.get("run", {}).get("stats", {}).get("requests", {}).get("failed", 0)
    passed = total - failed_count

    rows_html = []
    for exe in executions:
        name = exe.get("item", {}).get("name", "?")
        for assertion in exe.get("assertions", []):
            status = "FAIL" if assertion.get("error") else "PASS"
            style = "fail" if assertion.get("error") else "pass"
            rows_html.append(
                f'<tr><td>{name}</td><td>{assertion.get("assertion", "?")}</td>'
                f'<td class="{style}">{status}</td></tr>'
            )
    if not rows_html:
        rows_html.append('<tr><td colspan="3"><em>No assertions recorded</em></td></tr>')

    html = HTML_TEMPLATE.format(
        env=os.environ.get("ENVIRONMENT_NAME", "dev"),
        base=os.environ.get("DEV_API_URL", "?"),
        total=total, passed=passed, failed=failed_count,
        rows="\n".join(rows_html),
        model=os.environ.get("GENAI_MODEL_USED", "demo-stub"),
        tokens=os.environ.get("LLM_TOTAL_TOKENS", "0"),
        coll_hash=os.environ.get("COLLECTION_HASH", "n/a")[:16],
    )

    out = Path("reports/report_summary.html")
    out.write_text(html)
    print(f"  written: {out} ({len(html)} bytes)")

    gh_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_summary:
        with open(gh_summary, "a") as f:
            f.write(f"### Newman run summary\n")
            f.write(f"- Total: **{total}** · Passed: **{passed}** · Failed: **{failed_count}**\n")
            f.write(f"- Model: `{os.environ.get('GENAI_MODEL_USED', 'demo-stub')}`\n")
            f.write(f"- Collection hash: `{os.environ.get('COLLECTION_HASH', 'n/a')[:16]}...`\n")

    print()
    print(f"[OK] Summary written. Total: {total}, Passed: {passed}, Failed: {failed_count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
