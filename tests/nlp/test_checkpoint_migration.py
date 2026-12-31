"""Checkpoint migration must reject changes to the evaluation contract."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "checkpoint_migration", ROOT / "scripts/migrate_gemini_checkpoint.py"
)
migration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration)


def contracts():
    old = {
        "version": "nlp_balanced_v2",
        "source_sha256": "before",
        "method": "llm_full",
        "model": "frozen-model",
        "questions_sha256": "questions",
        "gold_sha256": "gold",
        "variants_sha256": "variants",
        "examples_sha256": "examples",
        "snapshot": {"feature_version": "frozen", "files": {"analytics.parquet": "data"}},
        "max_repairs": 2,
    }
    return old, {**old, "version": "benchmark", "source_sha256": "after"}


def test_metadata_rename_is_allowed():
    old, new = contracts()
    migration.validate_contract(old, new)


@pytest.mark.parametrize(
    "field",
    [
        "method",
        "model",
        "questions_sha256",
        "gold_sha256",
        "variants_sha256",
        "examples_sha256",
        "snapshot",
        "max_repairs",
    ],
)
def test_changed_evaluation_cannot_reuse_checkpoint(field):
    old, new = contracts()
    new[field] = "changed"
    with pytest.raises(ValueError, match="Evaluation contract changed: " + field):
        migration.validate_contract(old, new)


def test_added_or_removed_contract_field_is_rejected():
    old, new = contracts()
    with pytest.raises(ValueError, match="Contract fields changed"):
        migration.validate_contract(old, {**new, "new_option": True})
    new.pop("max_repairs")
    with pytest.raises(ValueError, match="Contract fields changed"):
        migration.validate_contract(old, new)


def test_unrelated_version_is_rejected():
    old, new = contracts()
    new["version"] = "other-benchmark"
    with pytest.raises(ValueError, match="declared benchmark rename"):
        migration.validate_contract(old, new)
