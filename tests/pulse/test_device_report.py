import pytest

from pulse.device_report import read_checks,read_resources,read_route,summarize,CHECKS


def test_timing_coverage_cannot_silently_drop_missing_checks():
    with pytest.raises(ValueError,match='Missing timing'):
        read_checks('checking no_clock (0)')
    text='\n'.join(f'checking {name} ({1 if name=="no_input_delay" else 0})' for name in CHECKS)
    assert read_checks(text)['no_input_delay']==1


def test_resources_read_header_not_fixed_column_position():
    text='| Site Type | Used | Fixed | Prohibited | Available | Util% |\n'
    for name,used,total in [('Slice LUTs',100,20800),('Slice Registers',150,41600),('Block RAM Tile',0.5,50),('DSPs',18,90)]:
        text+=f'| {name} | {used} | 0 | 0 | {total} | 0 |\n'
    result=read_resources(text)
    assert result['Block RAM Tile']['percent']==1
    assert result['DSPs']['percent']==20
    with pytest.raises(ValueError,match='Missing resource'):
        read_resources('| Site Type | Used | Available |\n')


def test_incomplete_route_and_missing_run_not_success(tmp_path):
    with pytest.raises(ValueError,match='Missing route'):
        read_route('No route status available')
    text='# of routable nets........ : 20 :\n# of fully routed nets...... : 19 :\n# of nets with routing errors..... : 1 :\n'
    result=read_route(text)
    assert result['# of routable nets']!=result['# of fully routed nets']
    with pytest.raises(ValueError,match='Incomplete'):
        summarize(tmp_path)


def fixture_run(path):
    import json
    metrics={'tool_version':'2025.2','part':'xc7a35tcpg236-1','top':'pulse_fit_top','target_mhz':'50','period_ns':'20',
             'registered_boundary':'1','setup_slack_ns':'1','hold_slack_ns':'-0.7',
             'internal_setup_slack_ns':'1','internal_hold_slack_ns':'0.1',
             'setup_startpoint':'stage/C','setup_endpoint':'active/CE','error_drc_count':'0',
             'block_ram_primitives':'1','extractor_primitives':'3000','decision_primitives':'2000',
             'active_register_primitives':'108','staging_register_primitives':'108'}
    (path/'metrics.tsv').write_text(''.join(f'{key}\t{value}\n' for key,value in metrics.items()))
    (path/'inputs.json').write_text(json.dumps({'source_sha256':{'example':'digest'}}))
    for name in ('clock.xdc','primitives.tsv','drc.rpt'): (path/name).write_text('fixture')
    text='| Site Type | Used | Available |\n'
    for name,used,total in [('Slice LUTs',100,20800),('Slice Registers',150,41600),('Block RAM Tile',0.5,50),('DSPs',18,90),('BUFGCTRL',1,32)]:
        text+=f'| {name} | {used} | {total} |\n'
    (path/'utilization-routed.rpt').write_text(text)
    (path/'check-timing.rpt').write_text('\n'.join(f'checking {name} (0)' for name in CHECKS))
    (path/'route-status.rpt').write_text('# of routable nets : 20 :\n# of fully routed nets : 20 :\n# of nets with routing errors : 0 :\n')
    (path/'timing-routed.rpt').write_text('core_clk {0.000 10.000} 20.000 50.000\n1.000 0.000 0 100 -0.700 -1.000 2 100 9.500 0.000 0 100\n')


def test_external_ooc_hold_is_visible_and_not_claimed_as_full_pass(tmp_path):
    fixture_run(tmp_path)
    result=summarize(tmp_path)
    assert result['registered_core_timing_passed']
    assert not result['global_ooc_timing_passed']
    assert result['hold_slack_ns']==-0.7


@pytest.mark.parametrize('key,value',[('internal_setup_slack_ns','-0.001'),
                                    ('internal_hold_slack_ns','-0.001'),
                                    ('registered_boundary','0'),('error_drc_count','1')])
def test_bad_registered_timing_or_evidence_cannot_pass(tmp_path,key,value):
    fixture_run(tmp_path)
    p=tmp_path/'metrics.tsv'; rows=dict(line.split('\t') for line in p.read_text().splitlines())
    rows[key]=value; p.write_text(''.join(f'{k}\t{v}\n' for k,v in rows.items()))
    assert not summarize(tmp_path)['registered_core_timing_passed']


def test_nan_is_not_treated_as_timing_success(tmp_path):
    fixture_run(tmp_path)
    p=tmp_path/'metrics.tsv'; p.write_text(p.read_text().replace('internal_setup_slack_ns\t1','internal_setup_slack_ns\tnan'))
    with pytest.raises(ValueError,match='Nonfinite'):
        summarize(tmp_path)


def test_unconstrained_paths_and_absent_clock_buffer_block_success(tmp_path):
    fixture_run(tmp_path)
    p=tmp_path/'check-timing.rpt'; p.write_text(p.read_text().replace('checking no_clock (0)','checking no_clock (1)'))
    assert not summarize(tmp_path)['registered_core_timing_passed']
    fixture_run(tmp_path)
    p=tmp_path/'utilization-routed.rpt'; p.write_text(p.read_text().replace('| BUFGCTRL | 1 | 32 |','| BUFGCTRL | 0 | 32 |'))
    assert not summarize(tmp_path)['registered_core_timing_passed']


def test_timing_exceptions_cannot_hide_slow_paths(tmp_path):
    fixture_run(tmp_path)
    (tmp_path/'clock.xdc').write_text('set_false_path -from [all_inputs]')
    with pytest.raises(ValueError,match='exceptions'):
        summarize(tmp_path)
