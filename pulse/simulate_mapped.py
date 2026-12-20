"""Verify a Vivado mapped functional netlist with the frozen raw waveform cases."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

from .simulate_decision import ROOT
from .waveform_vectors import export

DEFAULT_BIN=Path('C:/AMDDesignTools/2025.2/Vivado/bin')


def simulate(netlist,output,vivado_bin=DEFAULT_BIN):
    netlist=Path(netlist).resolve(); output=Path(output).resolve(); vivado_bin=Path(vivado_bin).resolve()
    if not netlist.is_file(): raise ValueError('Mapped netlist is missing')
    if output.exists() and any(output.iterdir()): raise ValueError('Choose a new/empty output directory')
    tools={name:vivado_bin/f'{name}.bat' for name in ('xvlog','xelab','xsim')}
    if any(not path.is_file() for path in tools.values()): raise ValueError('Vivado simulator tools missing')
    output.mkdir(parents=True,exist_ok=True)
    report={'schema':1,'executed_at_utc':datetime.now(timezone.utc).isoformat(),'status':'failed',
            'scope':'Vendor mapped functional simulation, no SDF delays or device clock-speed claim.',
            'netlist_sha256':hashlib.sha256(netlist.read_bytes()).hexdigest(),
            'source_sha256':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in
                             ('sim/pulse/mapped_classifier_tb.sv',
                              'pulse/simulate_mapped.py','pulse/waveform_vectors.py')},'commands':[]}

    def run(argv):
        record={'command':[str(a) for a in argv],'log':f'command-{len(report["commands"]):02d}.txt'}
        report['commands'].append(record)
        result=subprocess.run(argv,cwd=output,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=600)
        text=result.stdout+result.stderr
        (output/record['log']).write_text(text,encoding='utf-8')
        record['returncode']=result.returncode
        if result.returncode: raise RuntimeError(f'Mapped simulation command failed; see {output/record["log"]}')
        return text

    try:
        vectors=export(output/'vectors',random_count=0)
        # Frozen 11 fixtures always form the prefix; omit later synthetic cases
        # from this file so vendor readmemh has exactly the declared word count.
        raw=(output/'vectors/frames.mem').read_bytes().splitlines(keepends=True)
        frozen_raw=b''.join(raw[:11*1021])
        frozen_file=output/'frozen-frames.mem'; frozen_file.write_bytes(frozen_raw)
        report['frozen_frames_sha256']=hashlib.sha256(frozen_raw).hexdigest()
        report['parameter_packet_sha256']=vectors['parameter_packet_sha256']
        glbl=vivado_bin.parent/'data/verilog/src/glbl.v'
        run([str(tools['xvlog']),'-sv','-i',str(ROOT/'sim/pulse'),str(netlist),
             str(ROOT/'sim/pulse/mapped_classifier_tb.sv'),str(glbl)])
        run([str(tools['xelab']),'mapped_classifier_tb','glbl','-L','unisims_ver','-L','secureip',
             '-s','pulse_mapped','--mt','4'])
        # Bench defaults refer to the generated files in this working directory.
        # Avoid '=' plusargs being split by the Windows vendor batch loader.
        text=run([str(tools['xsim']),'pulse_mapped','--runall','--onerror','quit','--onfinish','quit'])
        marker='PASS: 44 mapped waveform classifications'
        if marker not in text or 'Fatal:' in text or 'FATAL:' in text:
            raise RuntimeError('Mapped simulation did not complete all assertions')
        report['checks']=[line for line in text.splitlines() if line.startswith('PASS:')]
        report['status']='passed'
    except Exception as error:
        report['error']=str(error)
        raise
    finally:
        (output/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('\n'.join(report['checks']))
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--netlist',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--vivado-bin',type=Path,default=DEFAULT_BIN)
    args=parser.parse_args(); simulate(args.netlist,args.output,args.vivado_bin)


if __name__=='__main__': main()
