import json
from pathlib import Path
import subprocess

import pytest

from pulse.simulate_mapped import simulate


def fake_tools(path):
    path.mkdir()
    for name in ('xvlog','xelab','xsim'): (path/f'{name}.bat').write_text('fake tool')


def test_missing_netlist_stops_before_report(tmp_path):
    with pytest.raises(ValueError,match='netlist'):
        simulate(tmp_path/'missing.v',tmp_path/'output',tmp_path/'bin')
    assert not (tmp_path/'output').exists()


def test_preserve_previous_mapped_evidence(tmp_path):
    net=tmp_path/'mapped.v'; net.write_text('netlist')
    output=tmp_path/'output'; output.mkdir(); (output/'report.json').write_text('old')
    with pytest.raises(ValueError,match='new/empty'):
        simulate(net,output,tmp_path/'bin')
    assert (output/'report.json').read_text()=='old'


def test_zero_exit_without_assertion_completion_cannot_pass(tmp_path,monkeypatch):
    net=tmp_path/'mapped.v'; net.write_text('netlist')
    fake_tools(tmp_path/'bin')
    monkeypatch.setattr(subprocess,'run',lambda *args,**kwargs: subprocess.CompletedProcess(args[0],0,'simulation stopped',''))
    with pytest.raises(RuntimeError,match='did not complete'):
        simulate(net,tmp_path/'output',tmp_path/'bin')
    report=json.loads((tmp_path/'output/report.json').read_text())
    assert report['status']=='failed' and len(report['commands'])==3


def test_compiler_failure_recorded_with_output(tmp_path,monkeypatch):
    net=tmp_path/'mapped.v'; net.write_text('netlist')
    fake_tools(tmp_path/'bin')
    monkeypatch.setattr(subprocess,'run',lambda *args,**kwargs: subprocess.CompletedProcess(args[0],1,'compile error',''))
    with pytest.raises(RuntimeError,match='command failed'):
        simulate(net,tmp_path/'output',tmp_path/'bin')
    report=json.loads((tmp_path/'output/report.json').read_text())
    assert report['status']=='failed' and report['commands'][0]['returncode']==1
    assert 'compile error' in (tmp_path/'output/command-00.txt').read_text()
