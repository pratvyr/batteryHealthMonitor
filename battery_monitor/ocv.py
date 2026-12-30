"""Open-circuit voltage (OCV) curve for a generic 1S Li-ion cell.

Points are typical textbook values for a 3.7 V nominal cell at rest,
not measured from a specific cell. Real cells differ by chemistry,
age and temperature, which is exactly why the coulomb counter does
most of the work and OCV is only used to re-anchor at rest.
"""

# (voltage, state of charge %) - must stay sorted by voltage
OCV_TABLE = [
    (3.00, 0.0), (3.30, 5.0), (3.50, 10.0), (3.60, 20.0),
    (3.70, 35.0), (3.75, 50.0), (3.85, 65.0), (3.95, 80.0),
    (4.05, 90.0), (4.15, 97.0), (4.20, 100.0),
]


def _interp(x, table, xi, yi):
    if x <= table[0][xi]:
        return table[0][yi]
    if x >= table[-1][xi]:
        return table[-1][yi]
    for a, b in zip(table, table[1:]):
        if a[xi] <= x <= b[xi]:
            if b[xi] == a[xi]:
                return a[yi]
            frac = (x - a[xi]) / (b[xi] - a[xi])
            return a[yi] + frac * (b[yi] - a[yi])
    return table[-1][yi]  # unreachable for sorted tables


def soc_from_ocv(voltage: float) -> float:
    """Estimate SoC % from a rested terminal voltage. Clamps outside 3.0-4.2 V."""
    if voltage != voltage:  # NaN guard
        raise ValueError("voltage is NaN")
    return _interp(float(voltage), OCV_TABLE, 0, 1)


def ocv_from_soc(soc_percent: float) -> float:
    """Inverse lookup: expected rested voltage for a given SoC %."""
    if not 0.0 <= soc_percent <= 100.0:
        raise ValueError("soc_percent must be between 0 and 100")
    return _interp(float(soc_percent), OCV_TABLE, 1, 0)
