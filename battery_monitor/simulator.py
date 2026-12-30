"""Simulate a discharge/charge profile without any hardware.

Voltage is OCV(SoC) minus I*R sag, with a made-up 80 mohm internal
resistance. Good enough to exercise the host code and the CLI.
"""
from .coulomb import CoulombCounter
from .ocv import ocv_from_soc

INTERNAL_RESISTANCE_OHM = 0.08


def simulate(capacity_mah=3000.0, start_soc=90.0, profile=None, step_s=60.0):
    """profile: list of (duration_minutes, current_ma). + = discharge.
    Yields dicts: t_s, current_ma, voltage, soc_percent, temp_c."""
    if profile is None:
        profile = [(30, 500), (10, 1500), (20, 200), (45, -1000), (15, 800)]
    counter = CoulombCounter(capacity_mah, start_soc)
    t = 0.0
    rows = []
    for minutes, current in profile:
        steps = max(1, int(minutes * 60 / step_s))
        for _ in range(steps):
            soc = counter.update(current, step_s)
            t += step_s
            sag = (current / 1000.0) * INTERNAL_RESISTANCE_OHM
            # crude self-heating: +1 C per amp of |current|, capped
            temp = 27.0 + min(12.0, abs(current) / 1000.0 * 4.0)
            rows.append({
                "t_s": t, "current_ma": float(current),
                "voltage": round(ocv_from_soc(soc) - sag, 3),
                "soc_percent": round(soc, 2), "temp_c": round(temp, 1),
            })
    return rows, counter
