"""Strictly summarize routed pulse-core evidence without hiding failed targets."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re

RESOURCE_NAMES=('Slice LUTs','Slice Registers','Block RAM Tile','DSPs','BUFGCTRL')
CHECKS=('no_clock','constant_clock','pulse_width_clock','unconstrained_internal_endpoints',
        'no_input_delay','no_output_delay','multiple_clock','generated_clocks','loops',
        'partial_input_delay','partial_output_delay','latch_loops')


def read_resources(text):
    resources={}; header=None
    for line in text.splitlines():
        if not line.strip().startswith('|'): continue
        cells=[x.strip() for x in line.strip().strip('|').split('|')]
        if cells[0]=='Site Type': header=cells; continue
        if header and cells[0] in RESOURCE_NAMES:
            row=dict(zip(header,cells))
            used=float(row['Used'].replace(',','')); available=float(row['Available'].replace(',',''))
            if not math.isfinite(used) or not math.isfinite(available) or available<=0 or used<0:
                raise ValueError('Invalid resource count')
            resources[cells[0]]={'used':used,'available':available,'percent':100*used/available}
    if not all(name in resources for name in RESOURCE_NAMES[:4]): raise ValueError('Missing resource rows')
    return resources


def read_checks(text):
    checks={key:int(value) for key,value in re.findall(r'checking (\w+) \((\d+)\)',text)}
    if set(CHECKS)-set(checks): raise ValueError('Missing timing coverage checks')
    return checks


def read_route(text):
    values={}
    for line in text.splitlines():
        fields=line.split(':')
        if len(fields)>=2 and fields[1].strip().isdigit():
            name=re.sub(r'\.+','',fields[0]).strip()
            values[name]=int(fields[1].strip())
    needed=('# of routable nets','# of fully routed nets','# of nets with routing errors')
    if any(name not in values for name in needed): raise ValueError('Missing route completion evidence')
    return values


def summarize(directory):
    directory=Path(directory)
    files=('metrics.tsv','inputs.json','clock.xdc','primitives.tsv','utilization-routed.rpt',
           'timing-routed.rpt','check-timing.rpt','route-status.rpt','drc.rpt')
    if any(not (directory/name).is_file() for name in files): raise ValueError('Incomplete routed evidence')
    metrics=dict(csv.reader((directory/'metrics.tsv').open(encoding='utf-8'),delimiter='\t'))
    if metrics['part']!='xc7a35tcpg236-1': raise ValueError('Wrong FPGA part')
    registered=metrics.get('registered_boundary')=='1'
    fields=['target_mhz','period_ns','setup_slack_ns','hold_slack_ns']
    if registered: fields+=['internal_setup_slack_ns','internal_hold_slack_ns']
    numeric={name:float(metrics[name]) for name in fields}
    if not all(math.isfinite(value) for value in numeric.values()): raise ValueError('Nonfinite timing evidence')
    if numeric['period_ns']<=0 or abs(numeric['period_ns']*numeric['target_mhz']-1000)>0.001:
        raise ValueError('Inconsistent clock target')
    resources=read_resources((directory/'utilization-routed.rpt').read_text())
    checks=read_checks((directory/'check-timing.rpt').read_text())
    route=read_route((directory/'route-status.rpt').read_text())
    retained={key:int(metrics[key]) for key in ('block_ram_primitives','extractor_primitives',
              'decision_primitives','active_register_primitives','staging_register_primitives')}
    complete=(route['# of routable nets']>0 and route['# of routable nets']==route['# of fully routed nets'] and
              route['# of nets with routing errors']==0)
    fit=(complete and all(r['used']<=r['available'] for r in resources.values()) and
         all(value>0 for value in retained.values()) and int(metrics['error_drc_count'])==0)
    coverage=all(value==0 for value in checks.values())
    # Pulse-width slack is the ninth field in the summary's twelve-column row.
    timing=(directory/'timing-routed.rpt').read_text()
    matches=re.findall(r'^\s*(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(\d+)\s+(\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(\d+)\s+(\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(\d+)\s+(\d+)\s*$',timing,re.M)
    if not matches: raise ValueError('Missing pulse width/timing summary row')
    if abs(float(matches[0][0])-numeric['setup_slack_ns'])>0.002 or abs(float(matches[0][4])-numeric['hold_slack_ns'])>0.002:
        raise ValueError('Inconsistent timing summary and path metrics')
    pulse_width=float(matches[0][8])
    clock=re.search(r'^\s*core_clk\s+\{[^}]+\}\s+(\d+\.\d+)\s+(\d+\.\d+)',timing,re.M)
    if clock is None: raise ValueError('Missing implemented clock summary')
    actual_period=float(clock[1])
    if abs(actual_period-numeric['period_ns'])>0.00051:
        raise ValueError('Implemented clock differs from requested period beyond 1 ps rounding')
    constraints=(directory/'clock.xdc').read_text()
    if re.search(r'\bset_(?:false_path|multicycle_path|disable_timing|max_delay)\b',constraints):
        raise ValueError('Unexpected timing exceptions; this experiment permits none')
    buffered=metrics.get('top')=='pulse_fit_top' and resources.get('BUFGCTRL',{}).get('used',0)>=1
    core_pass=(registered and buffered and fit and coverage and numeric['internal_setup_slack_ns']>=0 and
               numeric['internal_hold_slack_ns']>=0 and pulse_width>=0)
    manifest=json.loads((directory/'inputs.json').read_bytes())
    return {'schema':1,'source_sha256':manifest['source_sha256'],'tool_version':metrics['tool_version'],
            'part':metrics['part'],'registered_boundary':registered,**numeric,'resources':resources,
            'implemented_period_ns':actual_period,'implemented_frequency_mhz':1000/actual_period,
            'retained':retained,'route':route,'timing_checks':checks,'pulse_width_slack_ns':pulse_width,
            'physical_fit_passed':fit,'registered_core_timing_passed':core_pass,
            'global_ooc_timing_passed':numeric['setup_slack_ns']>=0 and numeric['hold_slack_ns']>=0 and pulse_width>=0,
            'critical_startpoint':metrics.get('internal_setup_startpoint',metrics['setup_startpoint']),
            'critical_endpoint':metrics.get('internal_setup_endpoint',metrics['setup_endpoint']),
            'scope':'Registered core timing only. Unassigned external OOC port diagnostics are retained; no final board I/O timing, bitstream or physical frequency measurement.',
            'evidence_sha256':{name:hashlib.sha256((directory/name).read_bytes()).hexdigest() for name in files}}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    args=parser.parse_args(); result=summarize(args.run)
    (args.run/'summary.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({key:result[key] for key in ('target_mhz','physical_fit_passed','registered_core_timing_passed','setup_slack_ns','hold_slack_ns')},indent=2))


if __name__=='__main__': main()
