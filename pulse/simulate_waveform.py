"""Reproduce raw-waveform extraction, integration and lifecycle RTL verification."""

import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil

from .simulate_decision import ROOT,run_command,simulate as simulate_decision
from .waveform_vectors import export

RTL=['rtl/pulse/pulse_statistics.sv','rtl/pulse/pulse_decision.sv','rtl/pulse/pulse_classifier.sv']
BENCHES=('statistics_tb','classifier_waveform_tb','classifier_protocol_tb')
SOURCES=[*RTL,'sim/pulse/classifier_driver.svh',*(f'sim/pulse/{name}.sv' for name in BENCHES),
         'pulse/waveform_vectors.py','pulse/simulate_waveform.py','pulse/simulate_decision.py',
         'pulse/integer_input.py','pulse/integer_vectors.py','pulse/integer_parameters.py',
         'docs/prototype/waveform-contract.md']


def arguments(bench,output,cases):
    args=[]
    if bench!='classifier_protocol_tb':
        args=[f'+FRAMES={output/"vectors/frames.mem"}',f'+COUNT={cases["frame_count"]}']
    if bench=='classifier_waveform_tb': args += [f'+BANKS={output/"vectors/banks.mem"}']
    return args


def check_mutations(output,records,cases):
    variants=[
        ('last_peak_wins',RTL[0],'sample_data>peak_value','sample_data>=peak_value','statistics_tb'),
        ('exclusive_window_end',RTL[0],'<=last_index','<last_index','statistics_tb'),
        ('wrong_nominal_total_length',RTL[0],'8: window_length=191;','8: window_length=190;','statistics_tb'),
        ('unlocked_inflight_update',RTL[2],'.cfg_valid(cfg_valid && !transaction_busy)',
         '.cfg_valid(cfg_valid)','classifier_waveform_tb'),
    ]
    results=[]
    for name,target,old,new,bench in variants:
        original=(ROOT/target).read_text(encoding='utf-8')
        if original.count(old)!=1: raise ValueError(f'Mutation anchor changed: {name}')
        source=output/f'mutant-{name}.sv'
        source.write_text(original.replace(old,new),encoding='utf-8')
        compiled=output/f'mutant-{name}.vvp'
        rtl=[str(source) if path==target else path for path in RTL]
        run_command(['iverilog','-g2012','-Wall','-I','sim/pulse','-s',bench,'-o',str(compiled),
                     *rtl,f'sim/pulse/{bench}.sv'],output,records)
        run_command(['vvp',str(compiled),*arguments(bench,output,cases)],output,records,
                    timeout=180,expect_failure=True)
        results.append({'injected_fault':name,'detected_by':bench,
                        'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                        'result':'expected assertion failure'})
    return results


def simulate(output):
    if Path.cwd().resolve()!=ROOT: raise ValueError('Run from the repository root')
    for tool in ('iverilog','vvp'):
        if shutil.which(tool) is None: raise ValueError(f'Missing {tool}; add Icarus Verilog to PATH')
    output=Path(output)
    if output.exists() and any(output.iterdir()):
        raise ValueError('Choose a new/empty directory; preserve earlier evidence')
    output.mkdir(parents=True,exist_ok=True)
    report={'schema':1,'executed_at_utc':datetime.now(timezone.utc).isoformat(),'status':'failed',
            'scope':'Fixed signed-code waveform-to-classification RTL simulation; no serial framing, physical acquisition, synthesis, routing, board or power measurement.',
            'source_sha256':{path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for path in SOURCES},
            'commands':[]}
    try:
        report['tools']={}
        for tool in ('iverilog','vvp'):
            report['tools'][tool]=run_command([tool,'-V'],output,report['commands']).splitlines()[0]
        cases=export(output/'vectors')
        report['vectors']={key:cases[key] for key in ('frame_count','random_count','seed','words_per_frame',
                            'frames_sha256','banks_sha256','frozen_sha256','parameter_packet_sha256')}
        report['benches']=[]
        for bench in BENCHES:
            compiled=output/f'{bench}.vvp'
            run_command(['iverilog','-g2012','-Wall','-I','sim/pulse','-s',bench,'-o',str(compiled),
                         *RTL,f'sim/pulse/{bench}.sv'],output,report['commands'])
            text=run_command(['vvp',str(compiled),*arguments(bench,output,cases)],output,report['commands'],timeout=180)
            markers=[line for line in text.splitlines() if line.startswith('PASS:')]
            if len(markers)!=1: raise RuntimeError(f'{bench} did not complete all checks')
            report['benches'].append({'name':bench,'checks':markers})
            print(markers[0],flush=True)
        report['mutation_checks']=check_mutations(output,report['commands'],cases)
        decision=simulate_decision(output/'decision-regression')
        report['decision_regression']={'status':decision['status'],'report':'decision-regression/report.json',
                                       'sha256':hashlib.sha256((output/'decision-regression/report.json').read_bytes()).hexdigest()}
        report['schedule']={'last_sample_to_statistics_valid_clocks':1003,
                            'last_sample_to_classification_valid_clocks':1013,
                            'scope':'Asserted in simulation; includes buffered synchronous scan/correction and decision. Sample gaps extend acquisition; output stalls extend delivery. No device frequency established.'}
        report['status']='passed'
    except Exception as error:
        report['error']=str(error)
        raise
    finally:
        (output/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f"PASS: {len(report['mutation_checks'])} deliberately faulty waveform variants rejected")
    print(f'Report and command logs: {output}')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); simulate(args.output)


if __name__=='__main__': main()
