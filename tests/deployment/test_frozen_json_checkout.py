"""Git checkouts must preserve the bytes covered by benchmark manifests."""

from pathlib import Path
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[2]
GIT = shutil.which("git")
ARTIFACTS = (
    "evaluation/questions/benchmark/questions.jsonl",
    "evaluation/questions/benchmark/ground_truth.jsonl",
    "evaluation/questions/benchmark/manifest.json",
    "evaluation/questions/nlp_hard_v1/challenge.jsonl",
    "evaluation/questions/nlp_hard_v1/ground_truth.jsonl",
    "evaluation/questions/nlp_hard_v1/robustness/questions.jsonl",
    "reports/benchmark/gemini_llm_full/run_manifest.json",
    "reports/benchmark/gemini_llm_full/checkpoint.jsonl",
)


@pytest.mark.skipif(GIT is None, reason="Git is needed to test checkout conversion")
@pytest.mark.parametrize("autocrlf", ("true", "input", "false"))
def test_checkout_preserves_frozen_json_bytes(tmp_path, autocrlf):
    repo = tmp_path / "repo"
    repo.mkdir()
    checkout = tmp_path / "checkout"
    checkout.mkdir()

    def git(*args):
        return subprocess.run(
            [GIT, "-c", f"core.autocrlf={autocrlf}", "-c", "core.safecrlf=false", *args],
            cwd=repo,
            check=True,
            capture_output=True,
        )

    git("init", "--quiet")
    (repo / ".gitattributes").write_bytes((ROOT / ".gitattributes").read_bytes())
    expected = {}
    for name in ARTIFACTS:
        payload = (ROOT / name).read_bytes()
        target = repo / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
        expected[name] = payload
    # Prove the Windows-mode test really enables Git's newline conversion for
    # ordinary text, while the frozen JSON files remain byte-for-byte intact.
    (repo / "checkout_probe.txt").write_bytes(b"ordinary text\n")
    git("add", "--", ".gitattributes", "checkout_probe.txt", *ARTIFACTS)
    git("checkout-index", "--all", "--prefix=" + checkout.as_posix() + "/")

    for name, payload in expected.items():
        assert (checkout / name).read_bytes() == payload, name
    newline = b"\r\n" if autocrlf == "true" else b"\n"
    assert (checkout / "checkout_probe.txt").read_bytes() == b"ordinary text" + newline
