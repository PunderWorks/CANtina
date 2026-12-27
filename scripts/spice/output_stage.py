#!/usr/bin/env python3
"""SPICE checks for one output channel (board.kdl, "Output").

PCM5102A -> 470 ohm, 2.2 nF -> 10 uF -> 10 kohm -> DRV632 -IN, 10 kohm || 47 pF feedback. The jack's
sleeve feeds both +IN pins through 10 kohm, with 10.5 kohm to GND. The driver reaches the tip through
33 ohm. The amplifier's ground differs from ours by "ground noise"; it reads tip minus its own ground.

    python3 scripts/spice/output_stage.py                 # exit 1 on any failing check
    python3 scripts/spice/output_stage.py --lift 10       # the first version of the circuit

The DRV632 is a single-pole op-amp (100 dB, 10 MHz: assumed, TI publishes neither) clamped to
VOH 3.1 V and VOL -3.0 V (SLOS681C 7.5). Its charge pump and distortion are not modelled.
"""
import argparse
import math
import sys

from measure import db, timing, tone
from ngspice_harness import NgSpice, report

# ---- Keep in sync with board.kdl ----
R_F, C_F, C_IN, R_IN, R_FB, C_FB = 470, 2.2e-9, 10e-6, 10e3, 10e3, 47e-12
R_SENSE, R_REF, R_OUT, R_LIFT, C_LIFT = 10e3, 10500, 33, 100, 100e-9
R_CABLE, C_CABLE = 0.2, 1e-9             # sleeve wire and contacts; a few metres of cable (assumed)
VOH, VOL = 3.1, -3.0


def netlist(freq, vdac, vnoise, lift, rload=10e3, tol=0.0, settle=None):
    step, stop = timing(freq, settle if settle is not None else (0.5 if freq < 1000 else 0.02))
    return f"""* one output channel
Vd dac 0 SIN(0 {vdac} {freq})
Rf dac f {R_F}
Cf f 0 {C_F}
Cin f g {C_IN}
Rin g inn {R_IN * (1 + tol)}
Rfb inn out {R_FB * (1 - tol)}
Cfb inn out {C_FB}
Rse sleeve inp {R_SENSE * (1 - tol)}
Rre inp 0 {R_REF * (1 + tol)}
Bg a 0 V = 1e5 * (v(inp) - v(inn))
Rp a b 1k
Cp b 0 1.59u
Bo out 0 V = max({VOL}, min({VOH}, v(b)))
Ro out tip {R_OUT}
Cc tip sleeve {C_CABLE}
Rl sleeve 0 {lift}
Cl sleeve 0 {C_LIFT}
Rc sleeve ag {R_CABLE}
Vn ag 0 SIN(0 {vnoise} {freq})
Rload tip ag {rload}
.tran {step:.4e} {stop:.4e}
.end
"""


def heard(sim, freq, **kw):
    """Amplitude the amplifier sees: tip minus the amplifier's own ground."""
    tr = sim.run(netlist(freq, **kw), ["tip", "ag"])
    return tone(tr.time, [a - b for a, b in zip(tr["tip"], tr["ag"])], freq)[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lift", type=float, default=R_LIFT, help="sleeve-to-GND resistor, ohm")
    a = ap.parse_args()
    sim, rows = NgSpice(), []
    ref = heard(sim, 1000, vdac=1, vnoise=0, lift=a.lift)
    rows.append(("gain 1 kHz", abs(db(ref) + 0.42) < 0.2, f"{db(ref):+.2f} dB"))
    for f in (20, 20000):
        g = db(heard(sim, f, vdac=1, vnoise=0, lift=a.lift) / ref)
        rows.append((f"flatness {f} Hz", abs(g) < 0.5, f"{g:+.2f} dB vs 1 kHz"))
    for f in (60, 1000, 10000):
        worst = min(-db(heard(sim, f, vdac=0, vnoise=0.3, lift=a.lift, tol=t) / 0.3) for t in (-0.01, 0, 0.01))
        rows.append((f"ground noise {f} Hz", worst >= 30, f"{worst:.1f} dB rejected at worst (1 % resistors); need 30"))
    # DAC full scale, 2.1 Vrms: clean at zero ground noise, and how much noise fits before clipping.
    for vn in (0.0, -0.1):      # negative: in phase with the inverted output, the worst case
        tr = sim.run(netlist(1000, 2.1 * math.sqrt(2), vn, a.lift), ["out"])
        lo, hi = min(tr["out"]), max(tr["out"])
        rows.append((f"full scale, {abs(vn)} V peak ground noise", lo > VOL + 0.005 and hi < VOH - 0.005,
                     f"driver {lo:.2f} to {hi:.2f} V (clips at {VOL} / {VOH})"))
    # The DAC's gain error is up to 6 %, or 7 % for the automotive substitute (SLAS859C, 8.5), so firmware
    # limits its output to -0.5 dBFS. Both at once, with ground noise.
    peak = 2.1 * math.sqrt(2) * 1.07 * 10 ** (-0.5 / 20)
    tr = sim.run(netlist(1000, peak, -0.1, a.lift), ["out"])
    lo, hi = min(tr["out"]), max(tr["out"])
    rows.append(("-0.5 dBFS, DAC gain +7 %, 0.1 V noise", lo > VOL + 0.005 and hi < VOH - 0.005,
                 f"driver {lo:.2f} to {hi:.2f} V (clips at {VOL} / {VOH})"))
    return report(rows)


if __name__ == "__main__":
    sys.exit(main())
