from pathlib import Path

import pytest

from pulse import simulate_waveform


def test_waveform_preflight_preserves_prior_evidence(tmp_path,monkeypatch):
    monkeypatch.setattr(simulate_waveform.shutil,'which',lambda _: 'tool')
    (tmp_path/'report.json').write_text('old run')
    with pytest.raises(ValueError,match='preserve earlier'):
        simulate_waveform.simulate(tmp_path)
    assert (tmp_path/'report.json').read_text()=='old run'


def test_missing_simulator_cannot_create_passing_report(tmp_path,monkeypatch):
    monkeypatch.setattr(simulate_waveform.shutil,'which',lambda _: None)
    with pytest.raises(ValueError,match='Missing iverilog'):
        simulate_waveform.simulate(tmp_path/'absent')
    assert not (tmp_path/'absent').exists()


def test_all_waveform_benches_have_correct_input_files():
    output=Path('build/example'); cases={'frame_count':186}
    assert simulate_waveform.arguments('classifier_protocol_tb',output,cases)==[]
    assert len(simulate_waveform.arguments('statistics_tb',output,cases))==2
    assert simulate_waveform.arguments('classifier_waveform_tb',output,cases)[-1].startswith('+BANKS=')


def test_failed_compile_is_recorded_and_raised(tmp_path,monkeypatch):
    import json
    monkeypatch.setattr(simulate_waveform.shutil,'which',lambda _: 'tool')
    def fail(*args,**kwargs): raise RuntimeError('compile failure')
    monkeypatch.setattr(simulate_waveform,'run_command',fail)
    with pytest.raises(RuntimeError,match='compile failure'):
        simulate_waveform.simulate(tmp_path)
    report=json.loads((tmp_path/'report.json').read_text())
    assert report['status']=='failed' and report['error']=='compile failure'
