# SPICE checks

ngspice through KiCad's bundled `libngspice`. `ngspice_harness.py` and `spice_lib.py` are copied from
the `pcb-design` skill so these run without it. Each script exits 1 if a check fails.

| Script | Checks |
|---|---|
| `ngspice_harness.py --selftest` | The simulator works |
| `input_stage.py` | One wired input: gain, flatness, ground-noise rejection for two kinds of source, ADC pin limits |
| `output_stage.py` | One output channel: gain, flatness, ground-noise rejection, clipping |
| `bt_power.py` | Bluetooth supply: the dip in VSYS at switch-on, and the fall time at switch-off |

`input_stage.py --lift 10` and `output_stage.py --lift 10` show the ground resistor first planned.

The component values at the top of each script are copies. Change them together with
`PCB/stackup/board.kdl`. Results are in [PCB/README.md](../../PCB/README.md#simulations-2026-12-26); what
each one leaves out is in the script's header.
