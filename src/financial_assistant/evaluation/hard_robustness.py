"""Deterministic seven-condition robustness inputs for the frozen hard benchmark."""

import json
from pathlib import Path
import re

from .challenge import digest
from .perturb import perturb

STYLES = {
    "original": "Câu gốc",
    "no_diacritics": "Không dấu",
    "lowercase": "Viết thường",
    "typo": "Gõ sai chính tả",
    "filler": "Thêm từ đệm",
    "teencode": "Teencode / viết tắt",
    "chat_style": "Văn nói kiểu chat",
}
SALT = "hard-v1-robustness-first"


def verify_surface(original, text):
    """Guard numbers, comparison signs and symbol spelling; not proof of full semantic equivalence."""
    if re.findall(r"\d+(?:[.,]\d+)?", original) != re.findall(r"\d+(?:[.,]\d+)?", text):
        raise ValueError("Perturbation changed numeric values/period components")
    if re.findall(r">=|<=|!=|==|[<>]", original) != re.findall(r">=|<=|!=|==|[<>]", text):
        raise ValueError("Perturbation changed comparison operators")
    symbols = re.findall(r"\b[A-Z][A-Z0-9]{2}\b", original)
    if any(not re.search(r"\b" + re.escape(s) + r"\b", text, re.IGNORECASE) for s in symbols):
        raise ValueError("Perturbation changed a three-character symbol")


def build_variants(questions):
    rows = []
    for style in STYLES:
        for q in questions:
            text = perturb(q, style, SALT)
            verify_surface(q["question"], text)
            rows.append(
                {
                    "question_id": q["question_id"],
                    "perturbation": style,
                    "question": text,
                    "changed": text != q["question"],
                }
            )
    return rows


def freeze_variants(folder, questions, source_manifest):
    folder = Path(folder)
    variants = build_variants(questions)
    content = "".join(
        json.dumps(v, ensure_ascii=False, sort_keys=True) + "\n" for v in variants
    ).encode("utf-8")
    manifest = {
        "benchmark_version": source_manifest["version"],
        "salt": SALT,
        "questions_sha256": source_manifest["files"]["challenge.jsonl"],
        "ground_truth_sha256": source_manifest["files"]["ground_truth.jsonl"],
        "variants_sha256": digest(content),
        "styles": STYLES,
        "questions_per_style": len(questions),
        "runs": len(variants),
        "note": "All seven styles, all items; frozen before predictions; no selection by outcome.",
    }
    files = {
        "questions.jsonl": content,
        "manifest.json": (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode(
            "utf-8"
        ),
    }
    if folder.exists() and any(folder.iterdir()):
        if any(
            not (folder / n).is_file() or (folder / n).read_bytes() != v for n, v in files.items()
        ):
            raise ValueError(
                "Frozen robustness inputs differ; create a new version/salt, do not overwrite"
            )
    else:
        folder.mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            (folder / name).write_bytes(data)
    return variants, manifest
