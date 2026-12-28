from __future__ import annotations
import re
from .models import Finding, ParsedDoc, Preset

WEASEL_RE = re.compile(
    r"\b(high throughput|low latency|ultra[- ]low latency|highly scalable|infinitely scalable|real[- ]time|blazingly fast|very fast|massive scale|minimal overhead|high availability)\b",
    re.IGNORECASE,
)
QUANT_RE = re.compile(
    r"(?:\b\d+(?:\.\d+)?\s*(?:ms|us|µs|s|sec|seconds?|qps|rps|tps|ops/s|req/s|mb/s|gb/s|mbps|gbps|kb|mb|gb|tb|pb|%|nines|99\.\d+%?|k|m|b)\b|\b\d{2,}[,.]\d+\b|\bp(?:50|90|95|99)\b)",
    re.IGNORECASE,
)
TBD_RE = re.compile(r"\b(TBD|TODO|FIXME|TK|XXX)\b")
MERMAID_TYPES = (
    "graph ", "flowchart ", "sequencediagram", "classdiagram", "statediagram",
    "erdiagram", "gantt", "pie", "gitgraph", "mindmap", "timeline", "c4context",
)
QPS_RE = re.compile(r"\b(\d+(?:[.,]\d+)?)\s*([kKmM])?\s*(?:qps|rps|req/s)\b", re.IGNORECASE)
PAYLOAD_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(B|KB|MB)\b\s*(?:payload|per request|avg|average|size|message|row)", re.IGNORECASE)
BW_MBPS_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(Mbps|Gbps)\b", re.IGNORECASE)


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9\s-]", " ", text.lower()).strip()


def run_rules(doc: ParsedDoc, preset: Preset, disabled_rules: set[str] | None = None) -> list[Finding]:
    disabled = disabled_rules or set()
    findings: list[Finding] = []
    status = doc.frontmatter.get("status", "").lower()
    is_draft = status in {"draft", "wip"}

    # R001: Required sections
    if "R001" not in disabled:
        headings_norm = [_norm(s.heading) for s in doc.sections]
        for label, keywords in preset.required_sections:
            matched = any(any(kw in h for kw in keywords) for h in headings_norm)
            if not matched:
                findings.append(Finding(
                    rule_id="R001",
                    severity="error",
                    line=1,
                    path=doc.path,
                    message=f"Missing required section: {label}",
                    hint=f"Add a heading covering '{label}' (expected keywords: {', '.join(keywords[:3])}).",
                ))

    # R002: Unquantified scale/performance claims
    if "R002" not in disabled and preset.check_unquantified_claims:
        for sec in doc.sections:
            has_quant = bool(QUANT_RE.search(sec.body))
            if has_quant:
                continue
            for offset, raw_line in enumerate(sec.body.splitlines(), start=1):
                m = WEASEL_RE.search(raw_line)
                if m:
                    findings.append(Finding(
                        rule_id="R002",
                        severity="warning",
                        line=sec.start_line + offset,
                        path=doc.path,
                        message=f"Unquantified claim '{m.group(0)}' in section '{sec.heading}'",
                        hint="Anchor with concrete numbers (e.g., p99 < 80ms, 15k peak QPS, 99.95% SLO, < 200 MB RAM).",
                    ))
                    break

    # R003: Mermaid diagram syntax & closure check
    if "R003" not in disabled:
        for fence in doc.fences:
            if not fence.closed:
                findings.append(Finding(
                    rule_id="R003",
                    severity="error",
                    line=fence.start_line,
                    path=doc.path,
                    message=f"Unclosed fenced code block (```{fence.lang})",
                    hint="Add closing ``` fence so Markdown/GitHub renderers do not swallow the rest of the RFC.",
                ))
            if fence.lang == "mermaid":
                non_empty = [l.strip() for l in fence.content.splitlines() if l.strip() and not l.strip().startswith("%%")]
                if not non_empty:
                    findings.append(Finding(
                        rule_id="R003",
                        severity="warning",
                        line=fence.start_line,
                        path=doc.path,
                        message="Empty Mermaid diagram block",
                        hint="Add a valid Mermaid header (e.g., 'flowchart LR') or remove the empty block.",
                    ))
                else:
                    first = non_empty[0].lower()
                    if not any(first.startswith(t) for t in MERMAID_TYPES):
                        findings.append(Finding(
                            rule_id="R003",
                            severity="error",
                            line=fence.start_line + 1,
                            path=doc.path,
                            message=f"Invalid Mermaid diagram header: '{non_empty[0]}'",
                            hint="Start with a supported diagram type such as 'flowchart LR', 'sequenceDiagram', or 'erDiagram'.",
                        ))
                    if fence.content.count("[") != fence.content.count("]") or fence.content.count("(") != fence.content.count(")"):
                        findings.append(Finding(
                            rule_id="R003",
                            severity="error",
                            line=fence.start_line,
                            path=doc.path,
                            message="Unbalanced brackets or parentheses inside Mermaid diagram",
                            hint="Check node labels inside [...] or (...) — unbalanced delimiters break GitHub Mermaid rendering.",
                        ))

    # R004: Capacity-math sanity check (QPS * payload vs stated bandwidth)
    if "R004" not in disabled and preset.check_capacity_math:
        for sec in doc.sections:
            qm = QPS_RE.search(sec.body)
            pm = PAYLOAD_RE.search(sec.body)
            bm = BW_MBPS_RE.search(sec.body)
            if qm and pm and bm:
                qps = float(qm.group(1).replace(",", ""))
                suffix = (qm.group(2) or "").lower()
                if suffix == "k":
                    qps *= 1_000
                elif suffix == "m":
                    qps *= 1_000_000
                pval = float(pm.group(1))
                punit = pm.group(2).upper()
                bytes_per_req = pval * (1 if punit == "B" else 1024 if punit == "KB" else 1024 * 1024)
                expected_mbps = (qps * bytes_per_req * 8.0) / 1_000_000.0
                stated_mbps = float(bm.group(1)) * (1000.0 if bm.group(2).lower() == "gbps" else 1.0)
                if stated_mbps > 0:
                    ratio = max(expected_mbps / stated_mbps, stated_mbps / expected_mbps)
                    if ratio > 3.5:
                        findings.append(Finding(
                            rule_id="R004",
                            severity="warning",
                            line=sec.start_line,
                            path=doc.path,
                            message=f"Capacity math mismatch in '{sec.heading}': {qps:,.0f} QPS × {pval:g}{punit} ≈ {expected_mbps:,.1f} Mbps, but doc states {stated_mbps:,.1f} Mbps",
                            hint="Verify bytes-vs-bits (×8) or KB-vs-MB units in your bandwidth calculation.",
                        ))

    # R005: Missing required metadata (author / status / date)
    if "R005" not in disabled and preset.require_frontmatter:
        for key in preset.require_frontmatter:
            alt_ok = key == "author" and "owner" in doc.frontmatter
            if key not in doc.frontmatter and not alt_ok:
                findings.append(Finding(
                    rule_id="R005",
                    severity="warning",
                    line=1,
                    path=doc.path,
                    message=f"Missing document metadata field: '{key}'",
                    hint=f"Add '{key}: ...' in YAML frontmatter (---) or top metadata lines.",
                ))

    # R006: Leftover TBD/TODO/FIXME markers in non-draft docs
    if "R006" not in disabled and not (is_draft and preset.allow_tbd_in_draft):
        for idx, line in enumerate(doc.lines, start=1):
            m = TBD_RE.search(line)
            if m:
                findings.append(Finding(
                    rule_id="R006",
                    severity="warning",
                    line=idx,
                    path=doc.path,
                    message=f"Unresolved placeholder '{m.group(0)}' in non-draft design doc",
                    hint="Resolve open placeholders or mark frontmatter 'status: draft'.",
                ))

    # R007: Shallow / empty sections check
    if "R007" not in disabled:
        for sec in doc.sections:
            if sec.level == 2:
                word_count = len(re.findall(r"\w+", sec.body))
                if word_count < 12:
                    findings.append(Finding(
                        rule_id="R007",
                        severity="info",
                        line=sec.start_line,
                        path=doc.path,
                        message=f"Section '{sec.heading}' looks stubby ({word_count} words)",
                        hint="Flesh out concrete invariants, numbers, or trade-offs before requesting review.",
                    ))

    return findings
