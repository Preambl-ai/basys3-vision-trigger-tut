import hashlib

import pytest

from pulse.waveform_vectors import build_frames,export,REFERENCE


def test_frozen_raw_frames_and_deterministic_generation():
    frames,identity=build_frames(random_count=4)
    assert build_frames(random_count=4)==(frames,identity)
    assert len([f for f in frames if f['origin']=='frozen M3 raw words'])==11
    by_name={f['name']:f for f in frames}
    assert by_name['boundary_peak_138']['status']==0
    assert by_name['boundary_peak_820']['status']==0
    assert by_name['boundary_peak_137']['status'] & 4
    assert by_name['boundary_peak_821']['status'] & 4
    assert by_name['tied_peaks_137_138']['peak']==137
    assert by_name['constant_-32768']['status']==4
    assert by_name['constant_32767']['status']==12
    assert by_name['nonpositive_total_0']['status']==8
    assert by_name['host_error_invalid_window_3']['status']==15
    assert all(f['statistics']==[0]*9 for f in frames if f['status'])


def test_raw_word_encoding_and_bank_hashes(tmp_path):
    result=export(tmp_path,random_count=0)
    raw=(tmp_path/'frames.mem').read_bytes()
    assert b'\r' not in raw
    assert hashlib.sha256(raw).hexdigest()==result['frames_sha256']
    words=raw.decode().splitlines()
    assert len(words)==result['frame_count']*1021
    frames,_=build_frames(random_count=0)
    for index,frame in enumerate(frames):
        row=[int(w,16) for w in words[index*1021:(index+1)*1021]]
        signed=[v-(1<<64) if v & (1<<63) else v for v in row]
        assert signed[:1001]==frame['codes']
        assert signed[1001:1004]==[frame['host_status'],frame['peak'],frame['status']]
        assert signed[1004:1013]==frame['statistics']
    assert hashlib.sha256((tmp_path/'banks.mem').read_bytes()).hexdigest()==result['banks_sha256']


def test_changed_raw_fixture_rejected(tmp_path):
    (tmp_path/'vectors').mkdir()
    for name in ('frozen.json','parameters.bin'):
        (tmp_path/name).write_bytes((REFERENCE/name).read_bytes())
    (tmp_path/'vectors/expected.json').write_bytes((REFERENCE/'vectors/expected.json').read_bytes())
    (tmp_path/'vectors/train_neutron_1291.mem').write_text('0000\n'*1001)
    with pytest.raises(ValueError,match='Raw sample|raw sample'):
        build_frames(tmp_path,random_count=0)


def test_negative_random_count_rejected():
    with pytest.raises(ValueError,match='Nonnegative'):
        build_frames(random_count=-1)
