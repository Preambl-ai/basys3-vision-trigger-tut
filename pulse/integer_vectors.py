"""Export signed input words and exact expected values for future RTL checks."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from .baseline import write_json
from .folded import BANKS, load_sources
from .integer_core import infer_bounded, infer_unbounded
from .integer_input import BASELINE, END, NONPOSITIVE_CHARGE, PRE, SAMPLES, TAILS, WINDOW, InputFormat, integer_statistics, quantize_inputs
from .integer_parameters import decode_packet
from .splits import DEFAULT_DATA, DEFAULT_MANIFEST, load_checked_split


def scalar_statistics(codes):
    """Direct Python sums, independent of the vectorized prefix-sum implementation."""
    q = [int(v) for v in codes]
    if len(q) != SAMPLES:
        raise ValueError('Expected 1001 integer samples')
    peak = max(range(len(q)), key=q.__getitem__)
    start, end = peak - PRE, peak + END + 1
    baseline = sum(q[:BASELINE])
    flag = WINDOW if start < BASELINE or end > SAMPLES else 0
    # Invalid windows use clipped reads only to make composite status bits
    # deterministic. All invalid-row statistics are then zero, never classified.
    def charge(a, b):
        return BASELINE * sum(q[max(0, min(a, SAMPLES)):max(0, min(b, SAMPLES))]) - (b - a) * baseline
    total = charge(start, end)
    if total <= 0:
        flag |= NONPOSITIVE_CHARGE
    values = [charge(peak + tail, end) for tail in TAILS]
    values += [charge(start, peak + 1), BASELINE * q[peak] - baseline, total]
    return peak, flag, [0]*9 if flag else values


def write_mem(path, codes):
    # Port words are signed 16-bit, including sign extension for narrower formats.
    path.write_text(''.join(f'{int(value) & 0xffff:04x}\n' for value in codes), encoding='ascii', newline='\n')


def read_mem(path):
    words = path.read_text(encoding='ascii').splitlines()
    if len(words) != SAMPLES or any(len(word) != 4 or any(c not in '0123456789abcdefABCDEF' for c in word) for word in words):
        raise ValueError('Expected 1001 four-digit hexadecimal words')
    values = [int(word, 16) for word in words]
    if any(v < 0 or v > 65535 for v in values):
        raise ValueError('Word exceeds signed 16-bit port representation')
    return np.asarray([v - 65536 if v & 0x8000 else v for v in values], dtype=np.int64)


def export_vectors(data, manifest, frozen_path, parameters_path, output):
    output = Path(output)
    if (output / 'expected.json').exists():
        raise ValueError('Vector package already exists; preserve it and choose a new output')
    frozen_raw = Path(frozen_path).read_bytes()
    frozen = json.loads(frozen_raw)
    sources = load_sources()
    if sources['hashes'] != frozen['source_hashes']:
        raise ValueError('Frozen source identities changed')
    if hashlib.sha256((Path(manifest) / 'summary.json').read_bytes()).hexdigest() != frozen['manifest_sha256']:
        raise ValueError('Manifest changed')
    packet = Path(parameters_path).read_bytes()
    if hashlib.sha256(packet).hexdigest() != frozen['parameter_packet_sha256']:
        raise ValueError('Parameter image changed')
    image = decode_packet(packet, sources['hashes']['preferred_model'])
    fmt = InputFormat(**image['format'])
    if fmt.sample_bits > 16:
        raise ValueError('Version-one stimulus files use a signed 16-bit port')
    x, y = load_checked_split(data, manifest, 'train')
    cases = []
    for label, name in ((0, 'neutron'), (1, 'gamma')):
        indices = np.flatnonzero(y == label)[:3]
        if len(indices) != 3:
            raise ValueError('Three training examples per class required')
        codes, input_status = quantize_inputs(x[indices], fmt)
        if np.any(input_status):
            raise ValueError('Chosen training vector cannot be represented')
        for index, row in zip(indices, codes):
            cases.append((f'train_{name}_{int(index)}', row, {'split':'train','row':int(index),'source_label':label}))
    low, high = -(1 << (fmt.sample_bits - 1)), (1 << (fmt.sample_bits - 1)) - 1
    zero = np.zeros(SAMPLES, dtype=np.int64)
    maximum = np.full(SAMPLES, low, dtype=np.int64); maximum[200:] = high
    late = zero.copy(); late[990] = high
    tie = zero.copy(); tie[5] = tie[210] = high
    negative = zero.copy(); negative[:128] = 10; negative[210] = 11
    cases += [(name, row, {'split':'synthetic','purpose':purpose}) for name, row, purpose in (
        ('zero_charge',zero,'reject flat input'), ('full_range_step',maximum,'valid supported-range extreme'),
        ('late_peak',late,'reject truncated integration window'), ('first_peak_tie',tie,'first maximum wins; invalid early window'),
        ('negative_charge',negative,'reject nonpositive baseline-corrected total'))]
    output.mkdir(parents=True, exist_ok=True)
    (output / 'parameters.bin').write_bytes(packet)
    bad = bytearray(packet); bad[-1] ^= 1
    try:
        decode_packet(bytes(bad))
    except ValueError:
        pass
    else:
        raise AssertionError('Corrupt-image fixture unexpectedly accepted')
    (output / 'corrupt-crc.bin').write_bytes(bad)
    expected = []
    for name, row, origin in cases:
        path = output / f'{name}.mem'
        write_mem(path, row)
        restored = read_mem(path)
        np.testing.assert_array_equal(restored, row)
        statistics = integer_statistics(restored[None, :], fmt)
        peak, flag, values = scalar_statistics(row)
        assert int(statistics['peaks'][0]) == peak and int(statistics['status'][0]) == flag
        np.testing.assert_array_equal(statistics['values'][0], values)
        banks = {}
        for bank_name in BANKS:
            coefficients = image['banks'][bank_name]['coefficients']
            result = infer_bounded(statistics, coefficients, image['coefficient_bits'])
            oracle = infer_unbounded(statistics, coefficients)
            assert int(result['margins'][0]) == oracle['margins'][0]
            assert int(result['predictions'][0]) == oracle['predictions'][0]
            banks[bank_name] = {'margin':int(result['margins'][0]),'prediction':int(result['predictions'][0])}
        expected.append({'name':name,'origin':origin,'file':path.name,'file_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                         'status':flag,'peak':peak,'statistics':values,'banks':banks})
    package = {'schema':1,'frozen_sha256':hashlib.sha256(frozen_raw).hexdigest(),'parameter_packet_sha256':image['packet_sha256'],
               'format':image['format'],'coefficient_bits':image['coefficient_bits'],'port_word_bits':16,'samples_per_case':SAMPLES,
               'word_encoding':'four hex digits, signed two-complement 16-bit word, sample order, LF newline; narrower codes sign-extended',
               'status_bits':{'1':'nonfinite host input','2':'host input/rounding range','4':'integration window','8':'nonpositive total charge'},
               'invalid_window_note':'Clipped reads determine composite flags, but all invalid-row statistics/margins are zero and prediction is -1.',
               'cases':expected,'expected_image_errors':{'corrupt-crc.bin':'CRC mismatch'},
               'scope':'Software-generated future RTL stimuli, not a passing RTL or FPGA experiment. Host nonfinite/range rejection is covered by software tests, not representable as an ordinary input-code word.'}
    write_json(output / 'expected.json', package)
    print(f'Exported {len(expected)} verified cases and four-bank expected outputs to {output}')
    return package


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=DEFAULT_DATA)
    parser.add_argument('--manifest',type=Path,default=DEFAULT_MANIFEST)
    parser.add_argument('--frozen',type=Path,required=True)
    parser.add_argument('--parameters',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    export_vectors(args.data,args.manifest,args.frozen,args.parameters,args.output)


if __name__ == '__main__':
    main()
