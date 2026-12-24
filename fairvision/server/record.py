"""The exported decision record. Formal terms belong here, not in the main interface."""
from __future__ import annotations

from html import escape

from fairvision import __version__


def record(check) -> dict:
    return {
        "tool": f"FairVision {__version__}", "file": check.file_name, "rows": check.rows, "mode": check.mode,
        "setup": check.setup.model_dump(), "groups": check.labels, "verdict": check.verdict,
        "margin": check.setup.margin, "tests": check.tests,
        "terms": {"rates.gap": "demographic (statistical) parity difference",
                  "match.gap": "conditional parity difference among matched records",
                  "flip.share": "share of decisions changed by altering only the protected attribute"},
        "steps": [s.model_dump() for s in check.steps],
        "alternatives": [c.model_dump() for c in check.candidates],
        "decision": check.decision.model_dump() if check.decision else None,
        "limits": "This record is not a certification or a statement of legal compliance.",
    }


def as_html(check) -> str:
    def table(value) -> str:
        if isinstance(value, dict):
            rows = "".join(f"<tr><th>{escape(str(k))}</th><td>{table(v)}</td></tr>" for k, v in value.items())
            return f"<table>{rows}</table>"
        if isinstance(value, list):
            return "".join(f"<div>{table(v)}</div>" for v in value)
        return escape("" if value is None else str(value))

    return ('<!doctype html><meta charset="utf-8"><title>FairVision decision record</title>'
            "<style>body{font:15px/1.5 system-ui;max-width:900px;margin:32px auto;padding:0 16px}"
            "table{border-collapse:collapse;margin:4px 0}th,td{border:1px solid #ccc;padding:4px 8px;"
            "text-align:start;vertical-align:top}</style><h1>FairVision decision record</h1>"
            + table(record(check)))
