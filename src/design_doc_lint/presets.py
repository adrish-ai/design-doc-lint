from __future__ import annotations
from .models import Preset

PRESETS: dict[str, Preset] = {
    "google-design-doc": Preset(
        name="google-design-doc",
        description="Standard Staff+ Engineering Design Doc (Goals, Non-Goals, Architecture, Failure Modes, SLOs, Security, Alternatives)",
        required_sections=(
            ("Context & Goals", ("context", "goal", "background", "overview", "problem")),
            ("Non-Goals / Out of Scope", ("non-goal", "non goal", "out of scope", "explicitly not")),
            ("Architecture & Data Flow", ("architecture", "design", "system design", "data flow", "detailed design")),
            ("Failure Modes & Rollback", ("failure", "rollback", "fault", "degradation", "disaster", "mitigation")),
            ("Observability & SLOs", ("observability", "slo", "sla", "metrics", "monitoring", "alert")),
            ("Security & Privacy", ("security", "privacy", "threat", "auth", "pii", "compliance")),
            ("Alternatives Considered", ("alternative", "trade-off", "tradeoff", "options considered")),
        ),
        require_frontmatter=("status", "author"),
    ),
    "aws-prfaq": Preset(
        name="aws-prfaq",
        description="Amazon Working Backwards PR/FAQ specification",
        required_sections=(
            ("Customer Problem", ("problem", "customer", "headline", "summary")),
            ("Solution & Experience", ("solution", "how it works", "experience")),
            ("Customer FAQ", ("customer faq", "external faq")),
            ("Internal / Technical FAQ", ("internal faq", "technical faq", "risks", "economics")),
        ),
        require_frontmatter=("status", "author"),
        check_capacity_math=False,
    ),
    "adr-nygard": Preset(
        name="adr-nygard",
        description="Michael Nygard Architecture Decision Record (Context, Decision, Consequences)",
        required_sections=(
            ("Context", ("context", "problem")),
            ("Decision", ("decision", "chosen option")),
            ("Consequences", ("consequence", "trade-off", "tradeoff", "impact")),
        ),
        require_frontmatter=("status", "date"),
        check_capacity_math=False,
    ),
    "interview-rfc": Preset(
        name="interview-rfc",
        description="System Design Interview RFC rubric (Requirements, Capacity, API/Schema, Architecture, Trade-Offs, Failure Modes)",
        required_sections=(
            ("Functional & Non-Functional Requirements", ("requirement", "scope", "goal")),
            ("Capacity & Scale Estimates", ("capacity", "estimate", "scale", "back-of-the-envelope", "qps")),
            ("API & Data Model", ("api", "schema", "data model", "storage")),
            ("High-Level Architecture", ("architecture", "high-level", "design")),
            ("Bottlenecks, Failure Modes & Trade-Offs", ("bottleneck", "failure", "trade-off", "tradeoff", "scaling")),
        ),
        require_frontmatter=(),
    ),
}


def get_preset(name: str) -> Preset:
    if name not in PRESETS:
        valid = ", ".join(sorted(PRESETS))
        raise ValueError(f"Unknown preset '{name}'. Available presets: {valid}")
    return PRESETS[name]
