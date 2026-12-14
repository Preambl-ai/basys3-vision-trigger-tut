"""Generate statistic-level RTL stimuli from immutable M3 evidence and big integers."""

import argparse
import hashlib
import json
from pathlib import Path
import random

from .folded import BANKS
from .integer_input import InputFormat, statistic_bounds
from .integer_parameters import decode_packet

REFERENCE = Path('docs/prototype/integer-reference')
WORDS_PER_CASE = 31
SEED = 20261214


def oracle(values, coefficients, status, bounds):
    """Independent scalar interface policy and unbounded partial sums."""
    if len(values) != 9 or len(coefficients) != 9 or not 0 <= status <= 15:
        raise ValueError('Malformed stimulus dimensions/status')
    if any(type(x) is not int or not -(1 << 31) <= x < (1 << 31) for x in values):
        raise ValueError('Statistics must fit signed 32-bit ports')
    if any(type(x) is not int or not -2048 <= x <= 2047 for x in coefficients):
        raise ValueError('Coefficients must fit signed 12-bit ports')
    if sum(abs(c)*b for c, b in zip(coefficients, bounds)) > (1 << 43)-1:
        raise ValueError('Unsafe bank cannot be activated')
    malformed = (any(abs(x) > b for x, b in zip(values, bounds)) or
                 (status != 0 and any(values)) or (status == 0 and values[8] <= 0))
    output_status = status | (16 if malformed else 0)
    partials, acc = [], 0
    for x, coefficient in zip(values, coefficients):
        acc += 0 if output_status else x*coefficient
        partials.append(acc)
    return {'status': output_status, 'margin': acc,
            'label': -1 if output_status else (0 if acc >= 0 else 1), 'partials': partials}


def build_cases(reference=REFERENCE, random_count=2000):
    if type(random_count) is not int or random_count < 0:
        raise ValueError('Nonnegative random case count required')
    reference = Path(reference)
    frozen_raw = (reference/'frozen.json').read_bytes()
    frozen = json.loads(frozen_raw)
    packet = (reference/'parameters.bin').read_bytes()
    digest = lambda raw: hashlib.sha256(raw).hexdigest()
    if digest(packet) != frozen['parameter_packet_sha256']:
        raise ValueError('Frozen packet hash mismatch')
    image = decode_packet(packet, frozen['source_hashes']['preferred_model'])
    if image['format'] != {'sample_bits': 16, 'fractional_bits': 4} or image['coefficient_bits'] != 12:
        raise ValueError('RTL contract requires frozen 16/4 input and 12-bit coefficients')
    original = json.loads((reference/'vectors/expected.json').read_bytes())
    if original['frozen_sha256'] != digest(frozen_raw) or original['parameter_packet_sha256'] != digest(packet):
        raise ValueError('Frozen vector identities mismatch')
    bounds = statistic_bounds(InputFormat(16, 4))
    cases = []

    def add(name, values, coefficients, status=0, source='synthetic'):
        result = oracle(values, coefficients, status, bounds)
        cases.append({'name': name, 'source': source, 'values': list(values),
                      'coefficients': list(coefficients), 'input_status': status, **result})

    for name in BANKS:
        coefficients = image['banks'][name]['coefficients']
        for case in original['cases']:
            add(name+'/'+case['name'], case['statistics'], coefficients, case['status'], 'M3 frozen statistics')
            if cases[-1]['margin'] != case['banks'][name]['margin'] or cases[-1]['label'] != case['banks'][name]['prediction']:
                raise ValueError('Original expected decision disagrees with independent oracle')
        for i in range(9):
            for sign in (-1, 1):
                values = [0]*8+[1]
                values[i] = sign*bounds[i] if i != 8 else bounds[i]
                add(f'{name}/bound_{i}_{sign}', values, coefficients)
        for sign in (-1, 1):
            add(f'{name}/all_bounds_{sign}', [sign*b for b in bounds[:8]]+[bounds[8]], coefficients)

    coefficients = [0]*7+[1, 0]
    for value in (-1, 0, 1):
        add(f'margin_{value}', [0]*7+[value, 1], coefficients)
    add('negative_2048', [0]*7+[bounds[7],1], [0]*7+[-2048,0])
    add('negative_times_negative', [0]*7+[-bounds[7],1], [0]*7+[-2048,0])
    add('exact_cancellation', [10,-10]+[0]*6+[1], [2047,2047]+[0]*7)
    # A bank just below the actual 44-bit guard, not merely the selected banks.
    edge = [2047,2047,2037]+[0]*6
    add('near_accumulator_limit_positive', bounds, edge)
    add('near_accumulator_limit_negative', bounds, [-x for x in edge])
    ordinary = image['banks'][BANKS[0]]['coefficients']
    for status in range(1,16):
        add(f'upstream_status_{status}', [0]*9, ordinary, status)
    for i, bound in enumerate(bounds):
        for value in (-bound-1, bound+1, -(1 << 31), (1 << 31)-1):
            values = [0]*8+[1]; values[i] = value
            add(f'malformed_{i}_{value}', values, ordinary)
    add('zero_total_without_status', [0]*9, ordinary)
    add('negative_total_without_status', [0]*8+[-1], ordinary)
    add('nonzero_with_upstream_error', [0]*8+[1], ordinary, 4)
    rng = random.Random(SEED)
    for i in range(random_count):
        values = [rng.randint(-b,b) for b in bounds[:8]]+[rng.randint(1,bounds[8])]
        add(f'random_{i}', values, image['banks'][BANKS[i % 4]]['coefficients'])
    return cases, {'frozen_sha256': digest(frozen_raw), 'parameter_packet_sha256': digest(packet),
                   'seed': SEED, 'random_count': random_count, 'bounds': bounds}


def export(output, reference=REFERENCE, random_count=2000):
    cases, identities = build_cases(reference, random_count)
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    words = []
    for case in cases:
        row = [*case['coefficients'], *case['values'], case['input_status'], case['status'],
               case['margin'], case['label'], *case['partials']]
        assert len(row) == WORDS_PER_CASE
        words.extend(f'{value & ((1 << 64)-1):016x}\n' for value in row)
    raw = ''.join(words).encode('ascii')
    (output/'cases.mem').write_bytes(raw)
    metadata = {'schema': 1, 'case_count': len(cases), 'words_per_case': WORDS_PER_CASE,
                **identities, 'cases_sha256': hashlib.sha256(raw).hexdigest(),
                'cases': cases, 'scope': 'Statistics-level RTL stimuli, not raw-waveform inference or new accuracy evidence.'}
    (output/'cases.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = export(args.output)
    print(f"Exported {result['case_count']} cases, {result['random_count']} seeded random cases")


if __name__ == '__main__':
    main()
