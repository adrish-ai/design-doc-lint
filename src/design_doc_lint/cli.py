from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from . import __version__
from .formatters import format_json, format_markdown, format_sarif, format_text
from .parser import parse_markdown
from .presets import PRESETS, get_preset
from .rules import run_rules


def _collect_files(paths: list[str]) -> list[Path]:
    out: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            out.extend(sorted(p.rglob("*.md")))
        elif p.is_file():
            out.append(p)
        else:
            raise FileNotFoundError(f"Path not found: {raw}")
    return out


def _load_config(explicit: str | None) -> dict:
    candidates = [Path(explicit)] if explicit else [Path(".designdoclint.json")]
    for c in candidates:
        if c.is_file():
            return json.loads(c.read_text(encoding="utf-8"))
    return {}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(
        prog="design-doc-lint",
        description="Lint Architecture RFCs, ADRs, and System Design docs for missing sections, unquantified scale claims, broken Mermaid, and capacity math mismatches.",
    )
    parser.add_argument("paths", nargs="*", help="Markdown files or directories to lint")
    parser.add_argument("--preset", default=None, choices=sorted(PRESETS), help="Validation preset (default: google-design-doc)")
    parser.add_argument("--format", default="text", choices=["text", "json", "markdown", "sarif"], help="Output format")
    parser.add_argument("--disable", default="", help="Comma-separated rule IDs to disable (e.g. R002,R007)")
    parser.add_argument("--config", default=None, help="Path to .designdoclint.json config file")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on warnings as well as errors")
    parser.add_argument("--list-presets", action="store_true", help="List available RFC/ADR presets and exit")
    parser.add_argument("--version", action="version", version=f"design-doc-lint {__version__}")

    args = parser.parse_args(argv)
    if args.list_presets:
        for name, p in PRESETS.items():
            print(f"{name:20s}  {p.description}")
        return 0

    if not args.paths:
        parser.error("Provide at least one Markdown file or directory to lint (or --list-presets).")

    cfg = _load_config(args.config)
    preset = get_preset(args.preset or cfg.get("preset", "google-design-doc"))
    disabled = {r.strip().upper() for r in (args.disable.split(",") if args.disable else cfg.get("disable", [])) if r.strip()}

    try:
        files = _collect_files(args.paths)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    all_findings = []
    for fpath in files:
        doc = parse_markdown(fpath.read_text(encoding="utf-8"), path=str(fpath))
        all_findings.extend(run_rules(doc, preset, disabled_rules=disabled))

    if args.format == "json":
        print(format_json(all_findings, len(files)))
    elif args.format == "markdown":
        print(format_markdown(all_findings, len(files)))
    elif args.format == "sarif":
        print(format_sarif(all_findings))
    else:
        print(format_text(all_findings, len(files)))

    has_err = any(f.severity == "error" for f in all_findings)
    has_warn = any(f.severity == "warning" for f in all_findings)
    if has_err or (args.strict and has_warn):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
