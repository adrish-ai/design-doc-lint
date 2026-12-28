# Changelog

## v1.0.0 — 2026-12-28
- Initial stable release of `design-doc-lint` CLI and GitHub Action (`action.yml`).
- Added 4 presets: `google-design-doc`, `aws-prfaq`, `adr-nygard`, and `interview-rfc`.
- Implemented 7 rules (`R001`–`R007`), including unquantified scale detection, Mermaid syntax validation, and QPS × payload bandwidth sanity checking.
- Added `text`, `json`, `markdown`, and GitHub Code Scanning `sarif` (2.1.0) formatters.
