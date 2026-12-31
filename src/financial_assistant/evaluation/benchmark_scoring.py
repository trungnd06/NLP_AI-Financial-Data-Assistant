"""Shared input helpers and execution scoring for the financial benchmark."""

import json
from pathlib import Path
import re

import pandas as pd

from .challenge import score as strict_score
from ..execution.runner import decode_value
from .nlp import close


def read_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def normalize_period(text):
    text = re.sub(r"(?<![0-9])((?:19|20)[0-9]{2})Q([1-4])", r"quý \2/\1", text)
    return re.sub(r"\bquý\s+quý\b", "quý", text, flags=re.IGNORECASE)


def score(q, truth, action, value):
    spec = q["answer_spec"]
    # Industry comparisons use one row of named company/industry values, without entity key columns.
    if (
        action == "execute"
        and q["expected_action"] == "execute"
        and spec["kind"] == "table"
        and not spec.get("keys")
    ):
        expected = decode_value(truth["result"])
        if not isinstance(value, pd.DataFrame) or len(value) != len(expected):
            return False, "row count/type mismatch"
        if value.columns.duplicated().any() or any(c not in value.columns for c in spec["values"]):
            return False, "missing/duplicate named value columns"
        for c in spec["values"]:
            if not all(close(a, b) for a, b in zip(value[c], expected[c])):
                return False, f"value mismatch: {c}"
        return True, "ok"
    return strict_score(q, truth, action, value)
