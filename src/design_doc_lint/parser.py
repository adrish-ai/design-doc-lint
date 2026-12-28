from __future__ import annotations
import re
from .models import CodeFence, ParsedDoc, Section

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*$")
FENCE_RE = re.compile(r"^```([a-zA-Z0-9_-]*)\s*$")
KV_RE = re.compile(r"^([A-Za-z0-9_-]+)\s*:\s*(.+?)\s*$")


def parse_markdown(text: str, path: str = "<stdin>") -> ParsedDoc:
    lines = text.splitlines()
    frontmatter: dict[str, str] = {}
    body_start = 0

    # Parse YAML frontmatter if present at line 1
    if len(lines) >= 3 and lines[0].strip() == "---":
        for i in range(1, min(len(lines), 40)):
            if lines[i].strip() == "---":
                for row in lines[1:i]:
                    m = KV_RE.match(row.strip())
                    if m:
                        frontmatter[m.group(1).lower()] = m.group(2).strip().strip('"\'')
                body_start = i + 1
                break

    # Also support inline RFC metadata headers like "**Author:** ..." in the top 15 lines
    for row in lines[body_start : body_start + 15]:
        cleaned = row.replace("**", "").strip().lstrip("- ")
        m = KV_RE.match(cleaned)
        if m and m.group(1).lower() in {"author", "owner", "status", "date", "reviewers", "created"}:
            frontmatter.setdefault(m.group(1).lower(), m.group(2).strip())

    fences: list[CodeFence] = []
    sections_raw: list[tuple[int, int, str]] = []
    in_fence = False
    fence_lang = ""
    fence_start = 0
    fence_buf: list[str] = []

    for idx in range(body_start, len(lines)):
        line_no = idx + 1
        line = lines[idx]
        fm = FENCE_RE.match(line.strip())
        if fm:
            if not in_fence:
                in_fence = True
                fence_lang = fm.group(1).lower()
                fence_start = line_no
                fence_buf = []
            else:
                fences.append(CodeFence(fence_lang, fence_start, line_no, "\n".join(fence_buf), True))
                in_fence = False
            continue
        if in_fence:
            fence_buf.append(line)
            continue
        hm = HEADING_RE.match(line)
        if hm:
            sections_raw.append((line_no, len(hm.group(1)), hm.group(2).strip()))

    if in_fence:
        fences.append(CodeFence(fence_lang, fence_start, len(lines), "\n".join(fence_buf), False))

    sections: list[Section] = []
    for i, (start_line, level, heading) in enumerate(sections_raw):
        end_line = (sections_raw[i + 1][0] - 1) if i + 1 < len(sections_raw) else len(lines)
        body = "\n".join(lines[start_line:end_line])
        sections.append(Section(heading=heading, level=level, start_line=start_line, end_line=end_line, body=body))

    return ParsedDoc(path=path, frontmatter=frontmatter, lines=lines, sections=sections, fences=fences)
