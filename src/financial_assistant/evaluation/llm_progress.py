"""Resumable LLM evaluation ledger: incomplete API runs never become complete accuracy claims."""

import json
import os
from pathlib import Path

from .challenge import digest


class ProviderUnavailable(RuntimeError):
    pass


class ModelOutputError(RuntimeError):
    pass


class MeasuredClient:
    def __init__(self, client):
        self.client, self.model = client, client.model
        self.begin()

    def begin(self):
        self.calls = self.cached_calls = self.input_tokens = self.output_tokens = 0
        self.models = set()

    def complete_json(self, system, messages):
        reply = self.client.complete_json(system, messages)
        self.calls += 1
        self.cached_calls += int(reply.cached)
        self.input_tokens += reply.input_tokens
        self.output_tokens += reply.output_tokens
        if reply.model:
            self.models.add(reply.model)
        if not reply.ok:
            text = reply.error or "Gemini unavailable"
            if any(
                marker in text
                for marker in (
                    "không phải JSON",
                    "Phản hồi bị cắt",
                    "Gemini không trả lời",
                    "Mô hình từ chối",
                )
            ):
                raise ModelOutputError(text)
            raise ProviderUnavailable(text)
        data = reply.data
        if (
            not isinstance(data, dict)
            or data.get("action")
            not in ("execute", "explain", "clarify", "no_data", "out_of_scope")
            or any(not isinstance(data.get(k, ""), str) for k in ("code", "message", "understood"))
            or not isinstance(data.get("assumptions", []), list)
            or any(not isinstance(x, str) for x in data.get("assumptions", []))
        ):
            raise ModelOutputError("Gemini response schema is invalid")
        return reply


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    os.replace(temporary, path)


class Ledger:
    def __init__(self, folder, contract, variants):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.signature = digest(
            json.dumps(contract, sort_keys=True, ensure_ascii=False).encode("utf-8")
        )
        self.contract = contract
        path = self.folder / "run_manifest.json"
        if path.exists():
            prior = json.loads(path.read_text(encoding="utf-8"))
            if prior.get("signature") != self.signature:
                raise ValueError(
                    "Checkpoint contract/source/model differs; use a new --run-id, do not mix results."
                )
        else:
            atomic_json(path, {"signature": self.signature, "contract": contract})
        self.path = self.folder / "checkpoint.jsonl"
        self.rows = []
        self.done = set()
        self.expected = {(v["question_id"], v["perturbation"]): v["question"] for v in variants}
        if self.path.exists():
            chunks = self.path.read_bytes().splitlines(keepends=True)
            valid = []
            for i, line in enumerate(chunks):
                try:
                    r = json.loads(line)
                except (ValueError, UnicodeDecodeError) as error:
                    if i != len(chunks) - 1:
                        raise ValueError("Invalid checkpoint row before last line") from error
                    self.path.write_bytes(b"".join(valid))
                    break
                key = (r["question_id"], r["perturbation"])
                if (
                    key not in self.expected
                    or key in self.done
                    or r["question"] != self.expected[key]
                ):
                    raise ValueError("Unknown/duplicate/modified checkpoint question")
                if r.get("run_signature") != self.signature:
                    raise ValueError("Checkpoint row belongs to another run")
                self.rows.append(r)
                self.done.add(key)
                valid.append(line)

    def append(self, row):
        key = (row["question_id"], row["perturbation"])
        if key not in self.expected or key in self.done or row["question"] != self.expected[key]:
            raise ValueError("Cannot append duplicate or changed input")
        row = {**row, "run_signature": self.signature}
        payload = (json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
        with self.path.open("ab") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        self.rows.append(row)
        self.done.add(key)


def summarize_progress(rows, variants, levels, status):
    styles = list(dict.fromkeys(v["perturbation"] for v in variants))
    results = []
    for style in styles:
        planned = sum(v["perturbation"] == style for v in variants)
        block = [r for r in rows if r["perturbation"] == style]
        n = len(block)
        k = sum(r["correct"] for r in block)
        results.append(
            {
                "perturbation": style,
                "questions": planned,
                "completed": n,
                "correct": k,
                "complete": n == planned,
                "accuracy": k / planned if n == planned else None,
                "partial_accuracy": k / n if n else None,
                "by_level": {
                    level: {
                        "questions": count,
                        "completed": sum(r["level"] == level for r in block),
                        "correct": sum(r["correct"] for r in block if r["level"] == level),
                    }
                    for level, count in levels.items()
                },
            }
        )
    complete = len(rows) == len(variants)
    return {
        "status": "completed" if complete else status,
        "completed": complete,
        "planned_runs": len(variants),
        "completed_runs": len(rows),
        "overall_accuracy": sum(r["correct"] for r in rows) / len(variants) if complete else None,
        "results": results,
        "input_tokens": sum(r.get("llm_input_tokens", 0) for r in rows),
        "output_tokens": sum(r.get("llm_output_tokens", 0) for r in rows),
        "completion_calls": sum(r.get("llm_calls", 0) for r in rows),
        "cache_hits": sum(r.get("cached_calls", 0) for r in rows),
    }
