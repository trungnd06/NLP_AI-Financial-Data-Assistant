"""Transparent development/calibration mix, not a new held-out estimate."""

from collections import Counter
import json
from pathlib import Path
import re

import pandas as pd

from ..execution.runner import decode_value
from .challenge import digest, dumps
from .challenge import score as strict_score
from .nlp import close

VERSION = "nlp_balanced_v1"
LEVELS = {
    "core": "60 câu test khuôn mẫu cũ",
    "compositional": "60 câu chức năng hiện có từ bộ khó, chuẩn hóa cách ghi kỳ",
}


def read_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def normalize_period(text):
    text = re.sub(r"(?<![0-9])((?:19|20)[0-9]{2})Q([1-4])", r"quý \2/\1", text)
    return re.sub(r"\bquý\s+quý\b", "quý", text, flags=re.IGNORECASE)


def freeze(root):
    root = Path(root)
    base = root / "evaluation/questions/nlp_bench_v2/test.jsonl"
    base_gold = root / "evaluation/ground_truth/nlp_bench_v2/ground_truth.jsonl"
    hard = root / "evaluation/questions/nlp_hard_v1/challenge.jsonl"
    hard_gold = hard.with_name("ground_truth.jsonl")
    inputs = [
        ("core", read_jsonl(base), {t["question_id"]: t for t in read_jsonl(base_gold)}),
        (
            "compositional",
            [q for q in read_jsonl(hard) if q["track"] == "supported"],
            {t["question_id"]: t for t in read_jsonl(hard_gold)},
        ),
    ]
    qs, truths = [], []
    for level, source, gold in inputs:
        assert len(source) == 60
        for q in source:
            qid = f"balanced1_{level}_{q['question_id']}"
            qs.append(
                {
                    "question_id": qid,
                    "question": normalize_period(q["question"]),
                    "source_question_id": q["question_id"],
                    "source_suite": "nlp_bench_v2" if level == "core" else "nlp_hard_v1",
                    "level": level,
                    "query_type": q["query_type"],
                    "template_family_id": f"{level}/{q['template_family_id']}",
                    "split": "calibration",
                    "expected_action": q["expected_action"],
                    "answer_spec": q["answer_spec"],
                }
            )
            truth = gold[q["question_id"]]
            truths.append(
                {
                    "question_id": qid,
                    "expected_action": truth["expected_action"],
                    "result": truth["result"],
                }
            )
    assert len(qs) == 120 and len({q["question_id"] for q in qs}) == 120
    folder = root / f"evaluation/questions/{VERSION}"
    contents = {
        "questions.jsonl": "".join(dumps(q) + "\n" for q in qs),
        "ground_truth.jsonl": "".join(dumps(q) + "\n" for q in truths),
    }
    manifest = {
        "version": VERSION,
        "questions": len(qs),
        "unique_question_texts": len({q["question"] for q in qs}),
        "by_level": dict(Counter(q["level"] for q in qs)),
        "by_action": dict(Counter(q["expected_action"] for q in qs)),
        "purpose": "Development/calibration suite aiming at moderate difficulty, not an independent held-out estimate.",
        "selection": "Include ALL 60 old test items and ALL 60 supported hard items; no per-item selection by correctness.",
        "transform": "Normalize every YYYYQn to quý n/YYYY and remove duplicate quý; keep gold and parser unchanged.",
        "sources": {
            p.relative_to(root).as_posix(): digest(p.read_bytes())
            for p in (base, base_gold, hard, hard_gold)
        },
        "files": {name: digest(text.encode("utf-8")) for name, text in contents.items()},
        "snapshot": json.loads(hard.with_name("manifest.json").read_text(encoding="utf-8"))[
            "snapshot"
        ],
        "limitation": "Reuses previously evaluated questions; mixture changes difficulty, not model capability. About 60% is a design aim, never a scoring rule.",
    }
    contents["manifest.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    if folder.exists() and any(folder.iterdir()):
        if any(
            not (folder / n).is_file() or (folder / n).read_bytes() != text.encode("utf-8")
            for n, text in contents.items()
        ):
            raise ValueError(
                "Frozen balanced suite differs; use a new version, do not overwrite measured inputs."
            )
    else:
        folder.mkdir(parents=True, exist_ok=True)
        for n, text in contents.items():
            (folder / n).write_bytes(text.encode("utf-8"))
    return qs, {t["question_id"]: t for t in truths}, manifest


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
