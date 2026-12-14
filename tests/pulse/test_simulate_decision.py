import subprocess

import pytest

from pulse import simulate_decision


def test_nonzero_simulator_exit_fails_with_diagnostic(tmp_path, monkeypatch):
    monkeypatch.setattr(subprocess, 'run', lambda *a, **k: subprocess.CompletedProcess(a[0], 1, 'FATAL: mismatch\n', ''))
    records = []
    with pytest.raises(RuntimeError,match='Command failed'):
        simulate_decision.run_command(['vvp','bad.vvp'],tmp_path,records)
    assert records[0]['returncode'] == 1
    assert 'FATAL: mismatch' in (tmp_path/records[0]['log']).read_text()


def test_timeout_does_not_look_like_success(tmp_path, monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0],kwargs['timeout'])
    monkeypatch.setattr(subprocess,'run',timeout)
    with pytest.raises(RuntimeError,match='timed out'):
        simulate_decision.run_command(['vvp','hang.vvp'],tmp_path,[],timeout=1)
    assert 'did not pass' in (tmp_path/'command-00.txt').read_text()


def test_missing_tool_stops_before_creating_evidence(tmp_path, monkeypatch):
    monkeypatch.setattr(simulate_decision.shutil,'which',lambda _: None)
    with pytest.raises(ValueError,match='Missing iverilog'):
        simulate_decision.simulate(tmp_path/'not-created')
    assert not (tmp_path/'not-created').exists()


def test_existing_evidence_is_not_overwritten(tmp_path, monkeypatch):
    monkeypatch.setattr(simulate_decision.shutil,'which',lambda _: 'tool')
    (tmp_path/'report.json').write_text('prior evidence')
    with pytest.raises(ValueError,match='preserve prior evidence'):
        simulate_decision.simulate(tmp_path)
    assert (tmp_path/'report.json').read_text() == 'prior evidence'


@pytest.mark.parametrize('code,text',[(0,'PASS'),(1,'tool error without assertion')])
def test_mutation_requires_actual_assertion_failure(tmp_path,monkeypatch,code,text):
    monkeypatch.setattr(subprocess,'run',lambda *a,**k: subprocess.CompletedProcess(a[0],code,text,''))
    with pytest.raises(RuntimeError,match='not rejected'):
        simulate_decision.run_command(['vvp','mutant'],tmp_path,[],expect_failure=True)
