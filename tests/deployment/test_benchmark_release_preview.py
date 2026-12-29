"""Release preparation must never authorize cleanup/push using an incomplete or mismatched run."""

import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
SPEC=importlib.util.spec_from_file_location('benchmark_release_preparation',ROOT/'scripts/prepare_benchmark_release.py')
release=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)


def fixture():
    styles=['original','no_diacritics','lowercase','typo','filler','teencode','chat_style']
    rule={k:'a'*64 for k in ('questions_sha256','ground_truth_sha256','variants_sha256')}
    rule['snapshot']={'feature_version':'fixture'}
    gem={**rule,'completed':True,'status':'completed','completed_runs':840,'planned_runs':840,
         'results':[{'perturbation':s,'complete':True,'completed':120,'accuracy':.9} for s in styles]}
    return rule,gem


def test_complete_matching_run_is_ready():
    assert release.ready_for_release(*fixture())


def test_incomplete_quota_run_is_not_ready():
    rule,gem=fixture();gem.update(completed=False,status='blocked',completed_runs=487)
    assert not release.ready_for_release(rule,gem)


def test_duplicate_styles_and_mismatched_gold_are_not_ready():
    rule,gem=fixture();gem['results'][6]['perturbation']='original'
    assert not release.ready_for_release(rule,gem)
    rule,gem=fixture();gem['ground_truth_sha256']='b'*64
    assert not release.ready_for_release(rule,gem)


def test_check_ready_does_not_delete_or_write_preview(tmp_path,monkeypatch,capsys):
    rule,gem=fixture();gem.update(completed=False,status='blocked',completed_runs=487,error='fixture quota')
    folder=tmp_path/'reports/benchmark'
    (folder/'gemini_llm_full').mkdir(parents=True)
    (folder/'summary.json').write_text(json.dumps(rule),encoding='utf-8')
    (folder/'gemini_llm_full/summary.json').write_text(json.dumps(gem),encoding='utf-8')
    sentinel=tmp_path/'keep-old-benchmark.txt';sentinel.write_text('unchanged')
    monkeypatch.setattr(release,'ROOT',tmp_path)
    monkeypatch.setattr(sys,'argv',['prepare_benchmark_release.py','--check-ready'])
    assert release.main()==2
    output=json.loads(capsys.readouterr().out)
    assert not output['ready_for_final_cleanup']
    assert sentinel.read_text()=='unchanged'
    assert not (tmp_path/'reports/build').exists()
