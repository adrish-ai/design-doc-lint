from __future__ import annotations
import json
from .models import Finding
from . import __version__

SARIF_LEVEL = {"error": "error", "warning": "warning", "info": "note"}


def format_text(findings: list[Finding], checked_files: int) -> str:
    if not findings:
        return f"PASS: {checked_files} design doc(s) checked — 0 issues found."
    lines = []
    for f in findings:
        tag = f.severity.upper().ljust(7)
        lines.append(f"{f.path}:{f.line}: [{tag}] {f.rule_id} {f.message}")
        lines.append(f"  hint: {f.hint}")
    errs = sum(1 for f in findings if f.severity == "error")
    warns = sum(1 for f in findings if f.severity == "warning")
    infos = sum(1 for f in findings if f.severity == "info")
    lines.append(f"\nSummary: {checked_files} file(s) checked -> {errs} error(s), {warns} warning(s), {infos} info")
    return "\n".join(lines)


def format_json(findings: list[Finding], checked_files: int) -> str:
    return json.dumps({
        "tool": "design-doc-lint",
        "version": __version__,
        "checked_files": checked_files,
        "summary": {
            "errors": sum(1 for f in findings if f.severity == "error"),
            "warnings": sum(1 for f in findings if f.severity == "warning"),
            "info": sum(1 for f in findings if f.severity == "info"),
        },
        "findings": [f.to_dict() for f in findings],
    }, indent=2)


def format_markdown(findings: list[Finding], checked_files: int) -> str:
    if not findings:
        return f"### design-doc-lint: PASS\n\nChecked `{checked_files}` file(s) — zero RFC/ADR issues found."
    rows = [
        "### design-doc-lint Report",
        "",
        "| File | Line | Severity | Rule | Finding |",
        "|---|---:|---|---|---|",
    ]
    for f in findings:
        rows.append(f"| `{f.path}` | {f.line} | **{f.severity.upper()}** | `{f.rule_id}` | {f.message} |")
    return "\n".join(rows)


def format_sarif(findings: list[Finding]) -> str:
    rules_seen: dict[str, dict] = {}
    results = []
    for f in findings:
        if f.rule_id not in rules_seen:
            rules_seen[f.rule_id] = {
                "id": f.rule_id,
                "shortDescription": {"text": f.message.split(":")[0]},
                "help": {"text": f.hint},
            }
        results.append({
            "ruleId": f.rule_id,
            "level": SARIF_LEVEL.get(f.severity, "warning"),
            "message": {"text": f"{f.message} — {f.hint}"},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": f.path.replace("\\", "/")},
                    "region": {"startLine": max(1, f.line)},
                }
            }],
        })
    sarif = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {
                "driver": {
                    "name": "design-doc-lint",
                    "version": __version__,
                    "informationUri": "https://github.com/adrish-ai/design-doc-lint",
                    "rules": list(rules_seen.values()),
                }
            },
            "results": results,
        }],
    }
    return json.dumps(sarif, indent=2)
