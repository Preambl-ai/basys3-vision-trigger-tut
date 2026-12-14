"""Raw signed-word frames and independent expectations for waveform RTL tests."""

import argparse
import hashlib
import json
from pathlib import Path
import random

import numpy as np

from .folded import BANKS
from .integer_input import InputFormat, integer_statistics
from .integer_parameters import decode_packet
from .integer_vectors import read_mem, scalar_statistics

REFERENCE = Path('docs/prototype/integer-reference')
SEED = 2026121401
WORDS_PER_FRAME = 1021


def build_frames(reference=REFERENCE, random_count=128):
    if type(random_count) is not int or random_count < 0:
        raise ValueError('Nonnegative random count required')
    reference = Path(reference)
    digest = lambda raw: hashlib.sha256(raw).hexdigest()
    frozen_raw = (reference/'frozen.json').read_bytes()
    frozen = json.loads(frozen_raw)
    packet = (reference/'parameters.bin').read_bytes()
    if digest(packet) != frozen['parameter_packet_sha256']:
        raise ValueError('Frozen parameter packet changed')
    image = decode_packet(packet,frozen['source_hashes']['preferred_model'])
    if image['format'] != {'sample_bits':16,'fractional_bits':4} or image['coefficient_bits'] != 12:
        raise ValueError('Incompatible frozen format')
    expected = json.loads((reference/'vectors/expected.json').read_bytes())
    if expected['frozen_sha256'] != digest(frozen_raw) or expected['parameter_packet_sha256'] != digest(packet):
        raise ValueError('Frozen fixture identity mismatch')
    frames = []

    def add(name, codes, host_status=0, origin='synthetic'):
        codes = [int(x) for x in codes]
        if len(codes)!=1001 or any(not -32768<=x<=32767 for x in codes):
            raise ValueError('Expected 1001 signed 16-bit codes')
        if type(host_status) is not int or not 0<=host_status<=3:
            raise ValueError('Expected two host status bits')
        peak,status,values = scalar_statistics(codes)
        status |= host_status
        if status: values = [0]*9
        decisions = {}
        for bank in BANKS:
            margin = sum(value*c for value,c in zip(values,image['banks'][bank]['coefficients']))
            decisions[bank] = {'margin':margin,'label':-1 if status else (0 if margin>=0 else 1)}
        frames.append({'name':name,'origin':origin,'codes':codes,'host_status':host_status,
                       'peak':peak,'status':status,'statistics':values,'banks':decisions})

    for case in expected['cases']:
        path = reference/'vectors'/case['file']
        if digest(path.read_bytes()) != case['file_sha256']:
            raise ValueError('Frozen raw sample file changed')
        add(case['name'],read_mem(path),origin='frozen M3 raw words')
        current = frames[-1]
        if (current['peak'],current['status'],current['statistics']) != (case['peak'],case['status'],case['statistics']):
            raise ValueError('Frozen preprocessing expectation changed')
        for bank in BANKS:
            if current['banks'][bank] != {'margin':case['banks'][bank]['margin'],'label':case['banks'][bank]['prediction']}:
                raise ValueError('Frozen decision expectation changed')

    for constant in (0,-32768,32767,-1):
        add(f'constant_{constant}',[constant]*1001)
    for peak in (0,1,127,137,138,139,819,820,821,999,1000):
        row = [0]*1001; row[peak]=32767
        add(f'boundary_peak_{peak}',row)
    for first,second in ((137,138),(138,820),(0,1000)):
        row=[-10]*1001; row[first]=row[second]=32767
        add(f'tied_peaks_{first}_{second}',row)
    for total in (0,-1):
        row=[0]*1001; row[200]=100; row[201]=-100+total
        add(f'nonpositive_total_{total}',row)
    row=[-32768]*1001; row[200]=-1
    add('negative_baseline_positive_corrected_peak',row)
    row=[32767]*128+[-32768]*873; row[200]=32767
    add('first_baseline_maximum_wins',row)
    # Single contributions directly inside/outside each inclusive boundary.
    for offset in (-11,-10,-9,0,1,4,5,9,10,14,15,19,20,26,27,39,40,180,181):
        row=[0]*1001; row[200]=32767
        if offset != 0: row[200+offset]=1234
        add(f'window_contribution_{offset}',row)
    for status in (1,2,3):
        row=[0]*1001; row[200]=100
        add(f'host_error_{status}',row,status)
        add(f'host_error_invalid_window_{status}',[0]*1001,status)
    rng=random.Random(SEED)
    for i in range(random_count):
        if i%2==0:
            row=[rng.randint(-32768,32767) for _ in range(1001)]
        else:
            baseline=rng.randint(-30000,20000)
            row=[baseline+rng.randint(-100,100) for _ in range(1001)]
            peak=rng.randint(138,820)
            for offset in range(181):
                row[peak+offset] = baseline+int(7000*(1-offset/181))
            row[peak]=baseline+8000
        add(f'random_waveform_{i}',row)
    # Compare direct Python sums to the independent NumPy prefix-sum path too.
    checked=integer_statistics(np.asarray([f['codes'] for f in frames],dtype=np.int64),InputFormat(16,4),
                               np.asarray([f['host_status'] for f in frames],dtype=np.uint8))
    for index,frame in enumerate(frames):
        if (int(checked['peaks'][index]),int(checked['status'][index]),checked['values'][index].tolist()) != (frame['peak'],frame['status'],frame['statistics']):
            raise AssertionError('Independent software preprocessing paths disagree')
    return frames, {'seed':SEED,'random_count':random_count,'frozen_sha256':digest(frozen_raw),
                    'parameter_packet_sha256':digest(packet),
                    'coefficients':{name:image['banks'][name]['coefficients'] for name in BANKS}}


def export(output,reference=REFERENCE,random_count=128):
    frames,identities=build_frames(reference,random_count)
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    words=[]
    for frame in frames:
        row=[*frame['codes'],frame['host_status'],frame['peak'],frame['status'],*frame['statistics']]
        for name in BANKS: row += [frame['banks'][name]['margin'],frame['banks'][name]['label']]
        assert len(row)==WORDS_PER_FRAME
        words.extend(f'{value & ((1<<64)-1):016x}\n' for value in row)
    raw=''.join(words).encode('ascii'); (output/'frames.mem').write_bytes(raw)
    coefficients=[value for name in BANKS for value in identities['coefficients'][name]]
    banks_raw=''.join(f'{value & 0xfff:03x}\n' for value in coefficients).encode('ascii')
    (output/'banks.mem').write_bytes(banks_raw)
    metadata={'schema':1,'frame_count':len(frames),'words_per_frame':WORDS_PER_FRAME,**identities,
              'frames_sha256':hashlib.sha256(raw).hexdigest(),'banks_sha256':hashlib.sha256(banks_raw).hexdigest(),
              'frames':[{key:value for key,value in frame.items() if key!='codes'} for frame in frames],
              'scope':'Raw signed-code waveform RTL verification, not new physical detector measurements or new model selection.'}
    (output/'frames.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
    return metadata


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); result=export(args.output)
    print(f"Exported {result['frame_count']} raw frames and all four banks")


if __name__=='__main__': main()
