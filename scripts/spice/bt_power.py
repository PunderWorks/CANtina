#!/usr/bin/env python3
"""SPICE checks for switching the BM83's supply (board.kdl, "Bluetooth").

5 V in -> wiring -> SS14 -> VSYS (20 uF, plus the rest of the board as a constant-current load) -> TLV75801P
-> 30 uF and the BM83. The regulator is a behavioural model from SBVS351D's limits: current limit
530-865 mA, 500 us typical start-up, 95 ohm discharge when off.

    python3 scripts/spice/bt_power.py                     # exit 1 on any failing check

Checks: VSYS stays high enough for +3V3 while the BM83's capacitors charge, even if the regulator
starts instantly at its highest current limit; and the supply falls over more than 640 us when
switched off (DS70005402H p. 49). Not modelled: the module's real current profile, which Microchip
doesn't publish, and losing the 5 V input while the module is running.
"""
import sys

from ngspice_harness import NgSpice, report
from spice_lib import corners, first_below, run_matrix

# ---- Keep in sync with board.kdl ----
C_VSYS, C_BT, R_DIV, R_PULLDOWN = 20e-6, 30e-6, 55.2e3, 95
I_BOARD = 0.35                            # A, everything on VSYS except the BM83
VSYS_FLOOR = 3.3 * 1.015 + 0.7 * I_BOARD  # +3V3 at its highest, plus TLV1117LV dropout: 0.7 V max at
                                         # 1 A, and proportional to current (a PMOS pass element)
FALL_MIN = 640e-6
SS14 = ".model SS14 D(IS=2u N=1.05 RS=0.19 CJO=110p)"   # 0.55 V at 1 A, the SS14's maximum


def on_netlist(vin, ilim, start, i_board):
    return f"""* supply switched on at 1 ms
{SS14}
Vin in 0 {vin}
Rw in a 0.3
D1 a vsys SS14
Cs vsys 0 {C_VSYS * 0.6}
Ib vsys 0 {i_board}
Vt tgt 0 PWL(0 0 1m 0 {1e-3 + start} 3.82 1 3.82)
Bldo vsys bt I = max(0, min({ilim}, 20*(min(v(tgt), v(vsys)) - v(bt))))
Cb bt 0 {C_BT}
Rd bt 0 {R_DIV}
.tran 1u 4m
.end
"""


def off_netlist(vbt, derate, load):
    return f"""* supply switched off at 0.1 ms
Vb src 0 {vbt}
S1 src bt ctl 0 SWM
S2 bt pd off 0 SWM
.model SWM SW(RON=0.01 ROFF=1G VT=0.5 VH=0.1)
Vc ctl 0 PWL(0 1 100u 1 101u 0 1 0)
Vo off 0 PWL(0 0 100u 0 101u 1 1 1)
Rp pd 0 {R_PULLDOWN}
Cb bt 0 {C_BT * derate}
Rd bt 0 {R_DIV}
Bl bt 0 I = {load} * min(1, max(0, v(bt)))
.tran 2u 20m
.end
"""


def main():
    sim = NgSpice()
    rows = run_matrix(
        sim, "on", lambda vin, start, i: on_netlist(vin, 0.865, start, i),
        corners(vin=(4.75, 5.25), start=(1e-6, 500e-6), i=(I_BOARD,)), ["vsys", "bt"],
        lambda tr, c: (min(tr["vsys"][len(tr.time) // 10:]) > VSYS_FLOOR,
                       f"VSYS low {min(tr['vsys'][len(tr.time) // 10:]):.2f} V (floor {VSYS_FLOOR:.2f})"))

    def fall(tr, c):
        low = first_below(tr.time, tr["bt"], 0.1 * c["vbt"], after=1e-4)
        us = (low - 1e-4) * 1e6 if low else float("inf")
        return us > FALL_MIN * 1e6, f"falls to 10 % in {us:.0f} us (need > 640)"
    rows += run_matrix(sim, "off", off_netlist,
                       corners(vbt=(3.59,), derate=(0.6, 1.0), load=(0.0, 0.02, 0.05)), ["bt"], fall)
    # Information only: a peak-current burst at the moment of switch-off.
    tr = sim.run(off_netlist(3.59, 0.6, 0.15), ["bt"])
    rows.append(("info: off during a 150 mA burst", True, fall(tr, {"vbt": 3.59})[1]))
    return report(rows)


if __name__ == "__main__":
    sys.exit(main())
