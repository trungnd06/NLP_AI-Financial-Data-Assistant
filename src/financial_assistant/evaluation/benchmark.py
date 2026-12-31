"""Financial benchmark: fixed 90 core / 30 compositional calibration items."""

from collections import Counter
import json
from pathlib import Path

from .benchmark_scoring import read_jsonl, normalize_period
from .challenge import dumps, digest

VERSION = "benchmark"
LEVELS = {
    "core": "90 mục cơ bản (60 test + 30 dev, chọn theo họ/ID)",
    "compositional": "30 mục tổ hợp (3 mục mỗi họ supported, theo vị trí cố định)",
}


def selected_sources(root):
    root = Path(root)
    base = root / "evaluation/questions/nlp_bench_v2"
    test = read_jsonl(base / "test.jsonl")
    dev = read_jsonl(base / "dev.jsonl")
    families = sorted({q["query_type"] for q in dev})
    chosen = []
    for i, f in enumerate(families):
        block = sorted((q for q in dev if q["query_type"] == f), key=lambda q: q["question_id"])
        chosen += block[: 2 if i % 2 == 0 else 1]
    hard = read_jsonl(root / "evaluation/questions/nlp_hard_v1/challenge.jsonl")
    supported = [q for q in hard if q["track"] == "supported"]
    complex_items = []
    for f in sorted({q["template_family_id"] for q in supported}):
        block = sorted(
            (q for q in supported if q["template_family_id"] == f), key=lambda q: q["question_id"]
        )
        complex_items += block[::2]
    assert len(test) == 60 and len(chosen) == 30 and len(complex_items) == 30
    return [
        ("core", "nlp_bench_v2/test", test),
        ("core", "nlp_bench_v2/dev", chosen),
        ("compositional", "nlp_hard_v1/supported", complex_items),
    ]


def freeze(root):
    root = Path(root)
    gold = {
        q["question_id"]: q
        for q in read_jsonl(root / "evaluation/ground_truth/nlp_bench_v2/ground_truth.jsonl")
    }
    hard_gold = {
        q["question_id"]: q
        for q in read_jsonl(root / "evaluation/questions/nlp_hard_v1/ground_truth.jsonl")
    }
    qs, truths = [], []
    for level, suite, source in selected_sources(root):
        for q in source:
            qid = f"balanced2_{level}_{q['question_id']}"
            qs.append(
                {
                    "question_id": qid,
                    "question": normalize_period(q["question"]),
                    "source_question_id": q["question_id"],
                    "source_suite": suite,
                    "level": level,
                    "query_type": q["query_type"],
                    "template_family_id": f"{level}/{q['template_family_id']}",
                    "split": "calibration",
                    "expected_action": q["expected_action"],
                    "answer_spec": q["answer_spec"],
                }
            )
            truth = (hard_gold if level == "compositional" else gold)[q["question_id"]]
            truths.append(
                {
                    "question_id": qid,
                    "expected_action": truth["expected_action"],
                    "result": truth["result"],
                }
            )
    assert len(qs) == 120 and len({q["question_id"] for q in qs}) == 120
    paths = [
        "evaluation/questions/nlp_bench_v2/test.jsonl",
        "evaluation/questions/nlp_bench_v2/dev.jsonl",
        "evaluation/ground_truth/nlp_bench_v2/ground_truth.jsonl",
        "evaluation/questions/nlp_hard_v1/challenge.jsonl",
        "evaluation/questions/nlp_hard_v1/ground_truth.jsonl",
    ]
    contents = {
        "questions.jsonl": "".join(dumps(q) + "\n" for q in qs),
        "ground_truth.jsonl": "".join(dumps(t) + "\n" for t in truths),
    }
    manifest = {
        "version": VERSION,
        "questions": len(qs),
        "unique_question_texts": len({q["question"] for q in qs}),
        "by_level": dict(Counter(q["level"] for q in qs)),
        "by_action": dict(Counter(q["expected_action"] for q in qs)),
        "purpose": "Development/calibration benchmark; NOT independent held-out accuracy.",
        "selection": "ALL 60 test; dev sorted by query_type then question_id: 2 for even-index types, 1 otherwise (30); each supported hard family sorted by ID takes [::2] (30). No correctness field used.",
        "transform": "Normalize YYYYQn to quý n/YYYY, collapse duplicate quý, preserve gold and parser.",
        "sources": {p: digest((root / p).read_bytes()) for p in paths},
        "files": {p: digest(text.encode("utf-8")) for p, text in contents.items()},
        "snapshot": json.loads(
            (root / "evaluation/questions/nlp_hard_v1/manifest.json").read_text(encoding="utf-8")
        )["snapshot"],
        "limitation": "Previously evaluated questions and correlated families do not estimate general-user accuracy. Scores are measured from execution results, not selected to reach a target.",
    }
    contents["manifest.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    folder = root / f"evaluation/questions/{VERSION}"
    if folder.exists() and any(folder.iterdir()):
        if any(
            not (folder / p).is_file() or (folder / p).read_bytes() != s.encode("utf-8")
            for p, s in contents.items()
        ):
            raise ValueError("Frozen benchmark differs; do not overwrite measured inputs.")
    else:
        folder.mkdir(parents=True, exist_ok=True)
        for p, s in contents.items():
            (folder / p).write_bytes(s.encode("utf-8"))
    return qs, {t["question_id"]: t for t in truths}, manifest
