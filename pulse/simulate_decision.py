"""Run reproducible, self-checking statistics-to-decision RTL simulations."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from .decision_vectors import export

ROOT = Path(__file__).resolve().parent.parent
BENCHES = ('decision_smoke_tb', 'decision_arithmetic_tb', 'decision_protocol_tb')
SOURCES = ['rtl/pulse/pulse_decision.sv', 'sim/pulse/decision_driver.svh',
           *(f'sim/pulse/{name}.sv' for name in BENCHES),
           'pulse/decision_vectors.py', 'pulse/simulate_decision.py',
           'pulse/integer_input.py', 'pulse/integer_parameters.py',
           'docs/prototype/decision-engine-contract.md']


def run_command(argv, output, records, timeout=120, expect_failure=False):
    """Capture diagnostics and fail on nonzero exit, including vvp $fatal."""
    record = {'command': [str(arg) for arg in argv], 'log': f'command-{len(records):02d}.txt'}
    records.append(record)
    try:
        result = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True,
                                encoding='utf-8', errors='replace', timeout=timeout)
    except subprocess.TimeoutExpired:
        record['timeout_seconds'] = timeout
        (output/record['log']).write_text('Command timed out. Simulation did not pass.\n', encoding='utf-8')
        raise RuntimeError(f'Command timed out: {argv[0]}') from None
    text = result.stdout + result.stderr
    (output/record['log']).write_text(text, encoding='utf-8')
    record['returncode'] = result.returncode
    if expect_failure:
        record['expected_assertion_failure'] = True
        if result.returncode == 0 or 'FATAL:' not in text:
            raise RuntimeError('Deliberately faulty RTL was not rejected by a testbench assertion')
        return text
    if result.returncode:
        raise RuntimeError(f'Command failed ({result.returncode}); see {output/record["log"]}')
    return text


def check_mutations(output, records, cases):
    """Prove the benches reject three deliberately introduced hardware bugs."""
    original = (ROOT/'rtl/pulse/pulse_decision.sv').read_text(encoding='utf-8')
    mutations = [
        ('unsigned_product', 'product = statistics[tap] * active[tap];',
         'product = $unsigned(statistics[tap]) * $unsigned(active[tap]);', 'decision_smoke_tb'),
        ('wrong_zero_tie', '((next_sum >= 0) ? 2\'sd0 : 2\'sd1)',
         '((next_sum > 0) ? 2\'sd0 : 2\'sd1)', 'decision_arithmetic_tb'),
        ('disabled_width_guard', "staging_bound > 64'd8796093022207", "1'b0", 'decision_protocol_tb'),
    ]
    results = []
    for name, old, new, bench in mutations:
        if original.count(old) != 1:
            raise ValueError(f'Mutation anchor changed: {name}')
        source = output/f'mutant-{name}.sv'
        source.write_text(original.replace(old,new),encoding='utf-8')
        compiled = output/f'mutant-{name}.vvp'
        run_command(['iverilog','-g2012','-Wall','-I','sim/pulse','-s',bench,'-o',str(compiled),
                     str(source),f'sim/pulse/{bench}.sv'],output,records)
        argv = ['vvp',str(compiled)]
        if bench == 'decision_arithmetic_tb':
            argv += [f'+CASES={output/"vectors/cases.mem"}', f'+COUNT={cases["case_count"]}']
        run_command(argv,output,records,expect_failure=True)
        results.append({'injected_fault':name,'detected_by':bench,
                        'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                        'result':'expected assertion failure'})
    return results


def simulate(output):
    if Path.cwd().resolve() != ROOT:
        raise ValueError('Run from the repository root')
    for executable in ('iverilog', 'vvp'):
        if shutil.which(executable) is None:
            raise ValueError(f'Missing {executable}; install Icarus Verilog and add its bin directory to PATH')
    output = Path(output)
    if output.exists() and any(output.iterdir()):
        raise ValueError('Choose a new or empty output directory; preserve prior evidence')
    output.mkdir(parents=True, exist_ok=True)
    report = {'schema': 1, 'executed_at_utc': datetime.now(timezone.utc).isoformat(),
              'status': 'failed', 'scope': 'Functional statistics-level RTL simulation only; no raw-waveform, routed frequency, board or power result.',
              'source_sha256': {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in SOURCES},
              'commands': []}
    try:
        report['tools'] = {}
        for executable in ('iverilog', 'vvp'):
            version = run_command([executable, '-V'], output, report['commands'])
            report['tools'][executable] = version.splitlines()[0]
        cases = export(output/'vectors')
        report['vectors'] = {key: cases[key] for key in ('case_count','random_count','seed','cases_sha256','frozen_sha256','parameter_packet_sha256')}
        report['benches'] = []
        for name in BENCHES:
            compiled = output/f'{name}.vvp'
            run_command(['iverilog','-g2012','-Wall','-I','sim/pulse','-s',name,'-o',str(compiled),
                         'rtl/pulse/pulse_decision.sv',f'sim/pulse/{name}.sv'], output, report['commands'])
            argv = ['vvp', str(compiled)]
            if name == 'decision_arithmetic_tb':
                argv += [f'+CASES={output/"vectors/cases.mem"}', f'+COUNT={cases["case_count"]}']
            result = run_command(argv, output, report['commands'])
            markers = [line for line in result.splitlines() if line.startswith('PASS:')]
            if len(markers) != (3 if name == 'decision_protocol_tb' else 1):
                raise RuntimeError(f'{name} exited without all completion checks')
            report['benches'].append({'name': name, 'checks': markers})
        report['mutation_checks'] = check_mutations(output,report['commands'],cases)
        report['schedule'] = {'request_to_result_valid_clocks': 9,
                              'minimum_initiation_interval_clocks': 10,
                              'basis': 'Assertions in arithmetic and continuous-ready protocol simulations; excludes preprocessing and result stalls. Testbench clock is not a device timing result.'}
        report['status'] = 'passed'
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        (output/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    for bench in report['benches']:
        for check in bench['checks']:
            print(check)
    print(f"PASS: {len(report['mutation_checks'])} deliberately faulty RTL variants rejected")
    print(f'Report and command logs: {output}')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    simulate(args.output)


if __name__ == '__main__':
    main()
