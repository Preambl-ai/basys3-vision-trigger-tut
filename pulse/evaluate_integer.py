"""Evaluate a frozen integer image without selecting precision from test data."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from .baseline import write_json
from .charge import predict
from .folded import BANKS, check_folding, load_sources
from .integer_core import infer_bounded, infer_unbounded
from .integer_input import InputFormat, preprocess
from .integer_parameters import decode_packet
from .integer_select import comparison
from .splits import DEFAULT_DATA, DEFAULT_MANIFEST, load_checked_split


def evaluate(data, manifest, frozen_path, parameters_path, output):
    output = Path(output)
    if (output / 'started.json').exists() or (output / 'evaluation.json').exists():
        raise ValueError('Evaluation directory already used; preserve it and choose a new output')
    raw = Path(frozen_path).read_bytes()
    frozen = json.loads(raw)
    sources = load_sources()
    if sources['hashes'] != frozen['source_hashes']:
        raise ValueError('Frozen protocol or model sources changed')
    if hashlib.sha256((Path(manifest) / 'summary.json').read_bytes()).hexdigest() != frozen['manifest_sha256']:
        raise ValueError('Manifest changed after precision selection')
    for name, expected in frozen['implementation_sha256'].items():
        if hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Integer implementation changed after freeze: {name}')
    packet = Path(parameters_path).read_bytes()
    if hashlib.sha256(packet).hexdigest() != frozen['parameter_packet_sha256']:
        raise ValueError('Parameter image changed after freeze')
    image = decode_packet(packet, frozen['source_hashes']['preferred_model'])
    selected = frozen['selected']
    if image['format'] != selected['format'] or image['coefficient_bits'] != selected['coefficient_bits']:
        raise ValueError('Frozen numerical format mismatch')
    if any(image['banks'][name]['coefficients'] != selected['banks'][name]['coefficients'] for name in BANKS):
        raise ValueError('Frozen coefficient mismatch')
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / 'started.json', {'started_at_utc': datetime.now(timezone.utc).isoformat(), 'frozen_sha256': hashlib.sha256(raw).hexdigest()})
    # No test matrix is read until all source, format and image checks above pass.
    x, y = load_checked_split(data, manifest, 'test')
    references, algebra_checks = check_folding(x, sources, {n: np.asarray(v) for n, v in frozen['float_folded_banks'].items()})
    statistics = preprocess(x, InputFormat(**image['format']))
    results, rows = {}, []
    for name in BANKS:
        coefficients = image['banks'][name]['coefficients']
        bounded = infer_bounded(statistics, coefficients, image['coefficient_bits'])
        oracle = infer_unbounded(statistics, coefficients)
        np.testing.assert_array_equal(bounded['margins'], oracle['margins'])
        np.testing.assert_array_equal(bounded['predictions'], oracle['predictions'])
        floating = predict(references[name], 0)
        quality = comparison(y, bounded['predictions'], floating)
        quality.update(changed_predictions=int(np.sum(bounded['predictions'] != floating)),
                       exact_big_integer_match=True, required_accumulator_bits=bounded['accumulator_bits'],
                       observed_max_absolute_margin=int(np.max(np.abs(bounded['margins']))),
                       proven_max_absolute_margin=bounded['bounds']['accumulator_abs_bound'])
        results[name] = quality
        rows.extend({'bank': name, 'test_row': i, 'source_label': int(label), 'floating_prediction': int(a),
                     'integer_prediction': int(b), 'status': int(flag), 'peak_sample': int(peak), 'integer_margin': int(margin)}
                    for i, (label, a, b, flag, peak, margin) in enumerate(zip(y, floating, bounded['predictions'], statistics['status'], statistics['peaks'], bounded['margins'])))
    result = {'evaluated_at_utc': datetime.now(timezone.utc).isoformat(), 'frozen_sha256': hashlib.sha256(raw).hexdigest(),
              'parameter_packet_sha256': image['packet_sha256'], 'format': image['format'], 'coefficient_bits': image['coefficient_bits'],
              'shared_accumulator_bits': selected['required_shared_accumulator_bits'], 'banks': results,
              'status_counts': {str(k): v for k, v in Counter(statistics['status'].tolist()).items()}, 'algebra_checks': algebra_checks,
              'evaluator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'test_used_for_precision_selection': False,
              'scope': 'Software integer reference on reused test benchmark; no RTL, FPGA timing, physical ADC calibration or customer validation.'}
    write_json(output / 'evaluation.json', result)
    with (output / 'predictions.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    plot_result(result, output / 'comparison.png')
    (output / 'README.md').write_text(report(result, frozen), encoding='utf-8')
    print(json.dumps({'format': result['format'], 'coefficient_bits': result['coefficient_bits'],
                      'banks': {n: {'correct': v['integer']['correct'], 'count': v['integer']['count'],
                                   'changed': v['changed_predictions'], 'agreement': v['prediction_agreement']} for n, v in results.items()}}, indent=2))
    return result


def plot_result(result, target):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    names = list(BANKS)
    labels = ['Learned primary', 'Learned low-FPR', 'Charge primary', 'Charge low-FPR']
    positions = np.arange(4)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].bar(positions-.16, [result['banks'][n]['floating']['balanced_accuracy'] for n in names], .32, label='Original float')
    axes[0].bar(positions+.16, [result['banks'][n]['integer']['balanced_accuracy'] for n in names], .32, label='Frozen integer')
    axes[0].set(xticks=positions, xticklabels=labels, ylabel='Test balanced accuracy', ylim=(0, 1.05), title='Classification quality')
    axes[0].legend(loc='lower left', fontsize=8)
    axes[1].bar(positions, [result['banks'][n]['prediction_agreement'] for n in names], color='#276997')
    axes[1].set(xticks=positions, xticklabels=labels, ylabel='Fraction of identical labels', ylim=(0, 1.05), title='Integer versus original floating decisions')
    for axis in axes:
        axis.tick_params(axis='x', labelrotation=20)
    fig.suptitle('Integer reference — software only; no FPGA timing measured', fontsize=12)
    fig.tight_layout()
    fig.savefig(target, dpi=150)
    plt.close(fig)


def report(result, frozen):
    fmt = result['format']
    lines = ['# Integer pulse-reference results', '', f"**Evaluated (UTC):** {result['evaluated_at_utc']}. **Scope:** software numerical reference only.", '',
             '## Selected numerical format', '',
             f"- Signed input: **{fmt['sample_bits']} bits**, with **{fmt['fractional_bits']} fractional bits** (step {2.**-fmt['fractional_bits']:g} stored units). This is not a physical ADC specification.",
             f"- Coefficients: **{result['coefficient_bits']} bits** per bank; no model retraining or threshold refitting.",
             f"- Conservative shared accumulator requirement: **{result['shared_accumulator_bits']} bits**. The software uses checked int64 operations; no RTL resource result is implied.",
             f"- Parameter image: **{frozen['parameter_packet_bytes']} bytes**, including compatibility metadata and CRC32. CRC is not authentication.",
             f"- Input range came from training only: nominal **{frozen['supported_nominal_range']}**. Quantized representability is checked separately at the positive edge.", '',
             '## Frozen test comparison', '', '| Bank | Float correct | Integer correct | Integer balanced accuracy | Changed labels | Agreement | Rejected |',
             '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for name in BANKS:
        r = result['banks'][name]
        lines.append(f"| {name} | {r['floating']['correct']}/{r['floating']['count']} | {r['integer']['correct']}/{r['integer']['count']} | {r['integer']['balanced_accuracy']:.2%} | {r['changed_predictions']} | {r['prediction_agreement']:.2%} | {r['integer']['rejected']} |")
    lines += ['', '![Integer and floating quality comparison](comparison.png)', '', '## What was verified', '',
              '- The original feature normalization and shared divisions were folded into linear decisions. Positive total charge is required; boundary cases are reported separately from nonboundary arithmetic errors.',
              '- Mean baseline subtraction is exact on quantized inputs: corrected values are scaled by 128 instead of rounding a mean divide.',
              '- All selected training, validation and test integer margins and labels matched a separate scalar Python-big-integer oracle.',
              '- Supported-range bounds cover possible input codes, not only observed samples. Unsafe coefficient/image formats are rejected before bounded multiplication.',
              '- Input rejection, peak ties, zero/negative charge, truncated windows, corrupted parameter images and invalid numerical metadata have explicit checks.', '',
              '## Selection and limits', '',
              'Twelve formats were considered on development data. All four validation banks had to meet the predeclared balanced-accuracy, false-positive, agreement and rejection limits. Selection minimized nominal frame-plus-bank storage; the image, bounds and implementation hashes were frozen before test access. All failures remain in the candidate record.',
              'The test is the same previously published 421-event benchmark. Precision was not selected or adjusted from these test results. Preserving the small linear model does not establish a substantial advantage over conventional processing, low-energy robustness or customer demand.',
              'No FPGA implementation, actual acquisition deadline, throughput, power or hot-update mechanism was measured. Next is a self-checking RTL implementation of the verified contract, followed by simulation and only then a routed/board experiment.', '',
              f"Frozen reference SHA-256: `{result['frozen_sha256']}`.", '',
              '[Declared contract](../integer-contract.md) · [Prior learned results](../learned-comparison/README.md) · [Reproduction commands](../../../pulse/README.md)']
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=DEFAULT_DATA)
    parser.add_argument('--manifest', type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument('--frozen', type=Path, required=True)
    parser.add_argument('--parameters', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    evaluate(args.data, args.manifest, args.frozen, args.parameters, args.output)


if __name__ == '__main__':
    main()
