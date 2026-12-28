"""Portable assumption-rich reports. Formula-safe CSV; no automatic persistence."""

import csv
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
import io
import json


LIMITATIONS = (
    "Illustrative partial budget, not realized savings or an agronomic recommendation. "
    "No verified weed control, model accuracy, spray precision, yield equivalence or current label compliance. "
    "Use proposed treatment area including equipment width and buffers. Review whole-field residual needs. "
    "All USD inputs exclude tax/financing unless entered explicitly."
)


def report(kind, inputs, results, context=None):
    return {
        "schema_version": 1,
        "kind": kind,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "inputs": asdict(inputs) if is_dataclass(inputs) else inputs,
        "results": results,
        "context": context or {},
        "limitations": LIMITATIONS,
    }


def json_report(record):
    return json.dumps(record, indent=2, allow_nan=False)


def csv_report(record):
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(["assumption_or_result", "value"])

    def cell(value):
        s = str(value)
        return (
            "'" + s
            if s.lstrip().startswith(("=", "+", "-", "@")) and not isinstance(value, (int, float))
            else s
        )

    def walk(value, path):
        if isinstance(value, dict):
            for key, item in value.items():
                walk(item, f"{path}.{key}" if path else key)
        elif isinstance(value, (list, tuple)):
            for i, item in enumerate(value):
                walk(item, f"{path}[{i}]")
        else:
            writer.writerow([cell(path), cell(value)])

    walk(record, "")
    return stream.getvalue()
