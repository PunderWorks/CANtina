"""Sine measurements shared by the audio simulations."""
import math


def tone(t, v, freq, cycles=4):
    """Amplitude and phase (radians) of `freq` in `v`, projected over the last whole `cycles`."""
    end, start = t[-1], t[-1] - cycles / freq
    s = c = m = span = 0.0
    points = [(a, b) for a, b in zip(t, v) if a >= start]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        m += (v0 + v1) / 2 * (t1 - t0)
        span += t1 - t0
    mean = m / span
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        dt, tm, vm = t1 - t0, (t0 + t1) / 2, (v0 + v1) / 2 - mean
        s += vm * math.sin(2 * math.pi * freq * tm) * dt
        c += vm * math.cos(2 * math.pi * freq * tm) * dt
    return 2 * math.hypot(s, c) / span, math.atan2(c, s)


def db(ratio):
    return 20 * math.log10(max(ratio, 1e-12))


def timing(freq, settle=0.0, cycles=4, points=400):
    """(tstep, tstop) covering `settle` seconds, then `cycles` (and one spare) of `freq`."""
    return 1 / freq / points, settle + (cycles + 1) / freq
