"""Audit and migrate the renamed benchmark checkpoint, preserving every measured prediction.

Only metadata-only migration from nlp_balanced_v2 to benchmark is allowed.
"""

import ast
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import yaml

from financial_assistant.evaluation.benchmark import VERSION, freeze
from financial_assistant.evaluation.benchmark_scoring import read_jsonl, score
from financial_assistant.evaluation.challenge import digest
from financial_assistant.evaluation.hard_robustness import build_variants
from financial_assistant.evaluation.llm_progress import atomic_json
from financial_assistant.execution.runner import decode_value
from financial_assistant.nlp.llm import llm_settings


def validate_contract(old, new):
    if old["version"] != "nlp_balanced_v2" or new["version"] != "benchmark":
        raise ValueError("This migration only permits the declared benchmark rename")
    if set(old) != set(new):
        raise ValueError("Contract fields changed")
    for key in old:
        if key not in ("version", "source_sha256") and old[key] != new[key]:
            raise ValueError("Evaluation contract changed: " + key)


def function_ast(path, name):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return ast.dump(
        next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name),
        include_attributes=False,
    )


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    folder = ROOT / "reports/benchmark/gemini_llm_full"
    prior = json.loads((folder / "run_manifest.json").read_text(encoding="utf-8"))
    old = prior["contract"]
    old_signature = digest(json.dumps(old, sort_keys=True, ensure_ascii=False).encode("utf-8"))
    if old_signature != prior["signature"]:
        raise ValueError("Stored contract signature is invalid")
    qs, truths, manifest = freeze(ROOT)
    qmap = {q["question_id"]: q for q in qs}
    variants = build_variants(qs)
    vmap = {(v["question_id"], v["perturbation"]): v["question"] for v in variants}
    app = yaml.safe_load((ROOT / "configs/app.yaml").read_text(encoding="utf-8"))
    _, model = llm_settings(app["nlp"])
    example_path = ROOT / f"evaluation/questions/{app['benchmark_version']}/examples.jsonl"
    new = {
        "version": VERSION,
        "method": "llm_full",
        "model": model,
        "questions_sha256": manifest["files"]["questions.jsonl"],
        "gold_sha256": manifest["files"]["ground_truth.jsonl"],
        "variants_sha256": digest(
            (ROOT / "evaluation/questions/benchmark/robustness.jsonl").read_bytes()
        ),
        "examples_sha256": digest(example_path.read_bytes()),
        "snapshot": manifest["snapshot"],
        "max_repairs": app["nlp"]["max_repairs"],
        "source_sha256": digest(
            b"".join(
                p.relative_to(ROOT).as_posix().encode() + p.read_bytes()
                for p in sorted((ROOT / "src/financial_assistant").rglob("*.py"))
            )
        ),
    }
    validate_contract(old, new)
    # The inference engine and execution/scoring primitives must match the revision used before this rename.
    critical = [
        "src/financial_assistant/nlp/generator.py",
        "src/financial_assistant/nlp/llm.py",
        "src/financial_assistant/nlp/prompts.py",
        "src/financial_assistant/nlp/knowledge.py",
        "src/financial_assistant/nlp/frame.py",
        "src/financial_assistant/nlp/schema_linking/catalog.py",
        "src/financial_assistant/nlp/semantic_parser.py",
        "src/financial_assistant/nlp/terms.py",
        "src/financial_assistant/nlp/spelling.py",
        "src/financial_assistant/nlp/conditions.py",
        "src/financial_assistant/nlp/exclusions.py",
        "src/financial_assistant/nlp/messages.py",
        "src/financial_assistant/execution",
        "src/financial_assistant/evaluation/nlp.py",
    ]
    checked = subprocess.run(["git", "diff", "--quiet", "104009c", "--", *critical], cwd=ROOT)
    if checked.returncode != 0:
        raise ValueError("Inference/execution primitives changed since the original run")
    if function_ast(
        ROOT / "src/financial_assistant/evaluation/balanced.py", "score"
    ) != function_ast(ROOT / "src/financial_assistant/evaluation/benchmark_scoring.py", "score"):
        raise ValueError("Renamed scoring function differs")
    historical = subprocess.check_output(
        ["git", "show", "0b42a5d:src/financial_assistant/evaluation/challenge.py"], cwd=ROOT
    ).decode("utf-8")
    previous_ast = ast.parse(historical)
    old_score = ast.dump(
        next(n for n in previous_ast.body if isinstance(n, ast.FunctionDef) and n.name == "score"),
        include_attributes=False,
    )
    if old_score != function_ast(ROOT / "src/financial_assistant/evaluation/challenge.py", "score"):
        raise ValueError("Strict result scoring changed")
    rows = read_jsonl(folder / "checkpoint.jsonl")
    seen = set()
    for r in rows:
        key = (r["question_id"], r["perturbation"])
        if key in seen or key not in vmap or r["question"] != vmap[key]:
            raise ValueError("Duplicate/changed checkpoint input")
        seen.add(key)
        if r.get("run_signature") != old_signature:
            raise ValueError("Row signature differs")
        q = qmap[r["question_id"]]
        if r["expected_action"] != q["expected_action"]:
            raise ValueError("Expected action changed")
        value = (
            decode_value(r["predicted_result"]) if r.get("predicted_result") is not None else None
        )
        correct, _ = score(q, truths[q["question_id"]], r["predicted_action"], value)
        if bool(correct) != r["correct"]:
            raise ValueError("Stored score cannot be reproduced")
    backup = (ROOT / "reports/build/checkpoint_backups" / old_signature).resolve()
    if not backup.is_relative_to((ROOT / "reports/build").resolve()):
        raise ValueError("Invalid backup path")
    backup.mkdir(parents=True, exist_ok=True)
    for name in ("run_manifest.json", "checkpoint.jsonl", "summary.json"):
        dest = backup / name
        if dest.exists() and dest.read_bytes() != (folder / name).read_bytes():
            raise ValueError("Backup already exists with different bytes")
        if not dest.exists():
            shutil.copyfile(folder / name, dest)
    signature = digest(json.dumps(new, sort_keys=True, ensure_ascii=False).encode("utf-8"))
    migrated = []
    for r in rows:
        migrated.append(
            {
                **r,
                "origin_run_signature": r.get("origin_run_signature", r["run_signature"]),
                "run_signature": signature,
            }
        )
    temp = folder / "checkpoint.jsonl.migrating"
    temp.write_text(
        "".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n" for r in migrated),
        encoding="utf-8",
    )
    temp.replace(folder / "checkpoint.jsonl")
    audit = {
        "migrated_at": datetime.now(timezone.utc).isoformat(),
        "reason": "metadata-only benchmark rename",
        "preserved_prediction_rows": len(rows),
        "old_signature": old_signature,
        "new_signature": signature,
        "old_contract": old,
        "new_contract": new,
        "backup": backup.relative_to(ROOT).as_posix(),
        "verified": "same questions/gold/variants/examples/model/repairs/snapshot; unchanged inference code; all saved scores reproduced",
        "old_checkpoint_sha256": digest((backup / "checkpoint.jsonl").read_bytes()),
        "new_checkpoint_sha256": digest((folder / "checkpoint.jsonl").read_bytes()),
    }
    atomic_json(
        folder / "run_manifest.json",
        {"signature": signature, "contract": new, "migration": "checkpoint_migration.json"},
    )
    s = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    s.update(
        version=VERSION, run_signature=signature, checkpoint_migration="checkpoint_migration.json"
    )
    atomic_json(folder / "summary.json", s)
    atomic_json(folder / "checkpoint_migration.json", audit)
    print(
        json.dumps(
            {
                "migrated": len(rows),
                "remaining": len(variants) - len(rows),
                "predictions_or_scores_changed": False,
                "backup": str(backup),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
