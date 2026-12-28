# design-doc-lint

[![CI](https://github.com/adrish-ai/design-doc-lint/actions/workflows/ci.yml/badge.svg)](https://github.com/adrish-ai/design-doc-lint/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-10b981.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)

A zero-dependency CLI and GitHub Action that lints **Architecture RFCs, ADRs, and System Design Documents** before code review — catching missing failure modes, unquantified scale claims (`"low latency"`, `"highly scalable"`), broken Mermaid diagrams, and capacity-math mismatches.

## Why It Exists
Most engineering design reviews waste the first 30 minutes asking the same questions: *What are the non-goals? What happens when Redis dies? What does "high throughput" mean in actual QPS? Does your bandwidth math match your payload size?* `design-doc-lint` catches those gaps automatically in CI with inline GitHub PR annotations (`SARIF 2.1.0`).

## Install

```bash
pipx install git+https://github.com/adrish-ai/design-doc-lint.git
# or with uv
uv tool install git+https://github.com/adrish-ai/design-doc-lint.git
```

## Quick Start

```bash
# Lint a directory of RFCs using the Google Design Doc preset
design-doc-lint docs/rfcs/ --preset google-design-doc --strict

# Lint a system design interview RFC
design-doc-lint my-rate-limiter.md --preset interview-rfc

# Emit GitHub Code Scanning SARIF 2.1.0
design-doc-lint docs/rfcs/ --format sarif > rfc-results.sarif
```

### Example Output on a Flawed RFC

```text
examples/flawed-rfc.md:1: [ERROR  ] R001 Missing required section: Non-Goals / Out of Scope
examples/flawed-rfc.md:4: [WARNING] R002 Unquantified claim 'blazingly fast' in section 'Overview'
examples/flawed-rfc.md:9: [ERROR  ] R003 Invalid Mermaid diagram header: 'not_a_valid_diagram'
examples/flawed-rfc.md:6: [WARNING] R004 Capacity math mismatch in 'Architecture': 50,000 QPS × 4KB ≈ 1,638.4 Mbps, but doc states 5.0 Mbps
examples/flawed-rfc.md:15: [WARNING] R006 Unresolved placeholder 'TBD' in non-draft design doc
```

## Built-in Presets & Rules

| Preset | Purpose |
|---|---|
| `google-design-doc` | Goals, Non-Goals, Architecture, Failure Modes & Rollback, Observability/SLOs, Security/Privacy, Alternatives |
| `aws-prfaq` | Customer Problem, Solution, Customer FAQ, Internal/Technical FAQ |
| `adr-nygard` | Context, Decision, Consequences |
| `interview-rfc` | Requirements, Capacity Estimates, API/Data Model, Architecture, Bottlenecks & Trade-Offs |

| Rule | Severity | What It Catches |
|---|---|---|
| `R001` | `error` | Missing required preset sections |
| `R002` | `warning` | Weasel scale claims (`"high throughput"`, `"low latency"`, `"scalable"`) with no numbers in that section |
| `R003` | `error` | Unclosed fences, invalid Mermaid headers, or unbalanced brackets breaking GitHub diagrams |
| `R004` | `warning` | Bandwidth math mismatch (`QPS × payload × 8` vs stated `Mbps`/`Gbps` off by >3.5×) |
| `R005` | `warning` | Missing frontmatter metadata (`author`/`owner`, `status`, `date`) |
| `R006` | `warning` | Unresolved `TBD` / `TODO` / `FIXME` placeholders in non-draft RFCs |
| `R007` | `info` | Stubby `<12`-word H2 sections |

## GitHub Action Usage

```yaml
- uses: adrish-ai/design-doc-lint@v1.0.0
  with:
    paths: "docs/rfcs"
    preset: "google-design-doc"
    strict: "true"
```

## License
MIT · Maintained by [Adrish AI](https://adrish.app)
