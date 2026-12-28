from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal

Severity = Literal["error", "warning", "info"]


@dataclass(frozen=True)
class Section:
    heading: str
    level: int
    start_line: int
    end_line: int
    body: str


@dataclass(frozen=True)
class CodeFence:
    lang: str
    start_line: int
    end_line: int
    content: str
    closed: bool = True


@dataclass(frozen=True)
class ParsedDoc:
    path: str
    frontmatter: dict[str, str]
    lines: list[str]
    sections: list[Section]
    fences: list[CodeFence]


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: Severity
    line: int
    message: str
    hint: str
    path: str = ""

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "severity": self.severity,
            "path": self.path,
            "line": self.line,
            "message": self.message,
            "hint": self.hint,
        }


@dataclass(frozen=True)
class Preset:
    name: str
    description: str
    required_sections: tuple[tuple[str, tuple[str, ...]], ...]
    require_frontmatter: tuple[str, ...] = ("status", "author")
    allow_tbd_in_draft: bool = True
    check_capacity_math: bool = True
    check_unquantified_claims: bool = True
    extra_metadata: dict = field(default_factory=dict)
