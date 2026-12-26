#!/usr/bin/env python3
"""SPICE checks for one wired input channel (board.kdl, "Wired inputs").

Signal leg: tip -> R_P -> 1 nF to GND -> 10 uF -> ADC pin (10 kohm to AVDD/2).
Sleeve leg, shared by left and right: sleeve -> R_M -> 2.2 nF to GND -> 22 uF -> both channels' M pins,
so it drives 5 kohm. Sleeve -> R_LIFT || C_LIFT -> GND.
The ADC reads the difference. "Ground noise" is a voltage between the source's ground and ours;
the source's signal rides on its own ground, and its sleeve reaches that ground through its own lift.

    python3 scripts/spice/input_stage.py                  # exit 1 on any failing check
    python3 scripts/spice/input_stage.py --lift 10        # the first version of the circuit

The PCM1865's own rejection (56 dB typical) and its input resistor matching are not modelled.
"""
import argparse
import math
import sys

from measure import db, timing, tone
from ngspice_harness import NgSpice, report

# ---- Keep in sync with board.kdl ----
R_P, C_RF, C_AC = 1000, 1e-9, 10e-6      # signal leg, one per channel
R_M, C_RF_M, C_AC_M = 604, 2.2e-9, 22e-6 # sleeve leg, one per jack
R_LIFT, C_LIFT = 1000, 10e-9
R_ADC, VREF = 10e3, 1.65                 # PCM1865: 10 kohm per pin, biased to AVDD/2
PIN_MIN, PIN_MAX = -1.7, 5.0             # PCM1865 absolute maximum on the analog pins
R_CABLE = 0.2                            # ohm, sleeve wire and contacts (assumed)
# (series resistance, ground lift). Amidala V2 board.kdl: 470 ohm, 10 ohm lift. The other extreme is
# a driver with no resistor whose sleeve is its ground, as on Vocalizer CAN.
SOURCES = {"direct driver": (0.1, 0.01), "Amidala V2": (470, 10)}


def netlist(freq, vsig, vnoise, source, lift, r_m, tol=0.0, settle=0.35):
    rs, src_lift = SOURCES[source]
    step, stop = timing(freq, settle if freq < 1000 else 0.02)
    return f"""* one input channel
Vn sg 0 SIN(0 {vnoise} {freq})
Vs sig sg SIN(0 {vsig} {freq})
Rs sig tip {rs}
Rsl sg slsrc {src_lift}
Rc slsrc sleeve {R_CABLE}
Rl sleeve 0 {lift}
Cl sleeve 0 {C_LIFT}
Rp tip pf {R_P * (1 + tol)}
Cpf pf 0 {C_RF * (1 + 5 * tol)}
Cp pf p {C_AC * (1 + 10 * tol)}
Rap p ref {R_ADC}
Rm sleeve mf {r_m * (1 - tol)}
Cmf mf 0 {C_RF_M * (1 - 5 * tol)}
Cm mf m {C_AC_M * (1 - 20 * tol)}
Ram m ref {R_ADC / 2}
Vref ref 0 {VREF}
.tran {step:.4e} {stop:.4e}
.end
"""


def diff_amplitude(sim, freq, **kw):
    tr = sim.run(netlist(freq, **kw), ["p", "m"])
    return tone(tr.time, [a - b for a, b in zip(tr["p"], tr["m"])], freq)[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lift", type=float, default=R_LIFT, help="sleeve-to-GND resistor, ohm")
    ap.add_argument("--rm", type=float, default=R_M, help="sleeve-leg series resistor, ohm")
    a = ap.parse_args()
    sim, rows = NgSpice(), []
    base = dict(lift=a.lift, r_m=a.rm)
    for source in SOURCES:
        ref = diff_amplitude(sim, 1000, vsig=1, vnoise=0, source=source, **base)
        rows.append((f"{source}: gain 1 kHz", ref > 0.83, f"{db(ref):+.2f} dB"))
        for f in (20, 20000):
            g = db(diff_amplitude(sim, f, vsig=1, vnoise=0, source=source, **base) / ref)
            rows.append((f"{source}: flatness {f} Hz", abs(g) < 0.5, f"{g:+.2f} dB vs 1 kHz"))
        for f, need in ((60, 26), (1000, 26), (10000, 20)):
            worst = min(-db(diff_amplitude(sim, f, vsig=0, vnoise=1, source=source, tol=t, **base) / ref)
                        for t in (-0.01, 0, 0.01))
            rows.append((f"{source}: ground noise {f} Hz", worst >= need,
                         f"{worst:.1f} dB rejected at worst (1 % R, 5 % C0G, 10 % 10 uF, 20 % 22 uF); need {need}"))
    # A 2.1 Vrms source from a direct driver, with 0.3 V peak of ground noise on top.
    tr = sim.run(netlist(1000, 2.1 * math.sqrt(2), 0.3, "direct driver", **base), ["p"])
    lo, hi = min(tr["p"]), max(tr["p"])
    rows.append(("ADC pin at 2.1 Vrms + 0.3 V noise", lo > PIN_MIN and hi < PIN_MAX,
                 f"{lo:.2f} to {hi:.2f} V (limits {PIN_MIN} to {PIN_MAX})"))
    return report(rows)


if __name__ == "__main__":
    sys.exit(main())
