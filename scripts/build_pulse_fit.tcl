# Run: vivado -mode batch -source scripts/build_pulse_fit.tcl -tclargs <MHz> <new output directory>
# Exact full core, variable ports; no board I/O or clock-generation wrapper.
if {$argc < 2 || $argc > 3} { error "Expected target MHz, new output directory, optional registered mode" }
set registered [expr {$argc == 3 && [lindex $argv 2] eq "registered"}]
if {$argc == 3 && !$registered} { error "Third argument must be registered" }
set top [expr {$registered ? "pulse_fit_top" : "pulse_classifier"}]
set mhz [lindex $argv 0]
if {![string is double -strict $mhz] || $mhz < 10 || $mhz > 200} {
    error "Target must be 10..200 MHz"
}
set repo [file dirname [file dirname [file normalize [info script]]]]
set output [file normalize [lindex $argv 1]]
if {[file exists [file join $output metrics.tsv]]} { error "Preserve existing results; choose another output" }
file mkdir $output
cd $output
set_param general.maxThreads 4
set period [expr {1000.0 / $mhz}]
set constraint [open clock.xdc w]
puts $constraint [format {create_clock -name core_clk -period %.6f [get_ports clk]} $period]
puts $constraint {set_clock_uncertainty 0.200 [get_clocks core_clk]}
puts $constraint {set_input_delay -clock core_clk -max 0.000 [get_ports -filter {DIRECTION == IN && NAME != clk}]}
puts $constraint {set_input_delay -clock core_clk -min 0.000 [get_ports -filter {DIRECTION == IN && NAME != clk}]}
puts $constraint {set_output_delay -clock core_clk -max 0.000 [all_outputs]}
puts $constraint {set_output_delay -clock core_clk -min 0.000 [all_outputs]}
close $constraint

if {[catch {
    foreach source {pulse_statistics.sv pulse_decision.sv pulse_classifier.sv} {
        read_verilog -sv [file join $repo rtl pulse $source]
    }
    if {$registered} { read_verilog -sv [file join $repo rtl pulse pulse_fit_top.sv] }
    read_xdc clock.xdc
    synth_design -top $top -part xc7a35tcpg236-1 -mode out_of_context -flatten_hierarchy none
    report_utilization -hierarchical -file utilization-synth.rpt
    write_checkpoint -force synthesized.dcp
    opt_design
    place_design
    route_design
    report_utilization -file utilization-routed.rpt
    report_utilization -hierarchical -file hierarchy-routed.rpt
    report_timing_summary -report_unconstrained -check_timing_verbose -max_paths 10 -file timing-routed.rpt
    report_timing -delay_type max -max_paths 10 -path_type full_clock_expanded -file critical-paths.rpt
    report_timing -delay_type min -max_paths 10 -path_type full_clock_expanded -file hold-paths.rpt
    # Only physical register-to-register paths establish this core's target.
    # Unassigned external OOC ports retain their separate diagnostic reports.
    report_timing -from [all_registers] -to [all_registers] -delay_type max -max_paths 10 -path_type full_clock_expanded -file internal-setup.rpt
    report_timing -from [all_registers] -to [all_registers] -delay_type min -max_paths 10 -path_type full_clock_expanded -file internal-hold.rpt
    check_timing -verbose -file check-timing.rpt
    report_route_status -file route-status.rpt
    report_drc -file drc.rpt
    write_checkpoint -force routed.dcp
    write_verilog -force -mode funcsim mapped.v

    set metrics [open metrics.tsv w]
    puts $metrics "tool_version\t[version -short]"
    puts $metrics "part\txc7a35tcpg236-1"
    puts $metrics "top\t$top"
    puts $metrics "registered_boundary\t$registered"
    puts $metrics "target_mhz\t$mhz"
    puts $metrics "period_ns\t$period"
    foreach {name delay} {setup max hold min} {
        set paths [get_timing_paths -delay_type $delay -max_paths 1]
        if {[llength $paths] != 1} { error "Missing $name timing path" }
        puts $metrics "${name}_slack_ns\t[get_property SLACK $paths]"
        puts $metrics "${name}_startpoint\t[get_property STARTPOINT_PIN $paths]"
        puts $metrics "${name}_endpoint\t[get_property ENDPOINT_PIN $paths]"
    }
    foreach {name delay} {internal_setup max internal_hold min} {
        set paths [get_timing_paths -from [all_registers] -to [all_registers] -delay_type $delay -max_paths 1]
        if {[llength $paths] != 1} { error "Missing $name path" }
        puts $metrics "${name}_slack_ns\t[get_property SLACK $paths]"
        puts $metrics "${name}_startpoint\t[get_property STARTPOINT_PIN $paths]"
        puts $metrics "${name}_endpoint\t[get_property ENDPOINT_PIN $paths]"
    }
    puts $metrics "error_drc_count\t[llength [get_drc_violations -quiet -filter {SEVERITY == Error}]]"
    set primitive_file [open primitives.tsv w]
    puts $primitive_file "name\tref_name"
    set ram_count 0
    set extractor_count 0
    set decision_count 0
    set active_count 0
    set staging_count 0
    foreach cell [get_cells -hier -filter {IS_PRIMITIVE == 1}] {
        set name [get_property NAME $cell]
        set ref [get_property REF_NAME $cell]
        puts $primitive_file "$name\t$ref"
        if {[string match RAMB* $ref]} { incr ram_count }
        set core_name [expr {$registered ? [string range $name 5 end] : $name}]
        if {[string match extractor/* $core_name]} { incr extractor_count }
        if {[string match decision/* $core_name]} { incr decision_count }
        if {[string match decision/active_reg* $core_name]} { incr active_count }
        if {[string match decision/staging_reg* $core_name]} { incr staging_count }
    }
    close $primitive_file
    puts $metrics "block_ram_primitives\t$ram_count"
    puts $metrics "extractor_primitives\t$extractor_count"
    puts $metrics "decision_primitives\t$decision_count"
    puts $metrics "active_register_primitives\t$active_count"
    puts $metrics "staging_register_primitives\t$staging_count"
    close $metrics
    if {$ram_count < 1 || $extractor_count < 1 || $decision_count < 1 || $active_count < 1 || $staging_count < 1} {
        error "Incomplete mapped hierarchy; inspect primitives and synthesis reports"
    }
} message]} {
    puts stderr "PULSE_BUILD_FAILED: $message"
    exit 1
}
puts "PULSE_BUILD_COMPLETE: $mhz MHz target routed; inspect timing metrics for pass/fail"
exit 0
