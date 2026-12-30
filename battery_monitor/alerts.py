"""Threshold alerts over one telemetry sample."""
from dataclasses import dataclass


@dataclass
class Thresholds:
    low_soc_percent: float = 15.0
    critical_soc_percent: float = 5.0
    max_temp_c: float = 45.0
    min_temp_c: float = 0.0
    max_discharge_ma: float = 3000.0
    max_charge_ma: float = 2000.0
    min_voltage: float = 3.0
    max_voltage: float = 4.25
    low_soh_percent: float = 80.0


def check_alerts(sample: dict, thresholds: Thresholds = Thresholds()) -> list[str]:
    """sample keys (all optional): soc_percent, voltage, current_ma,
    temp_c, soh_percent. Returns human-readable alert strings."""
    t, out = thresholds, []
    soc = sample.get("soc_percent")
    if soc is not None:
        if soc <= t.critical_soc_percent:
            out.append(f"CRITICAL: SoC {soc:.1f}% - charge now")
        elif soc <= t.low_soc_percent:
            out.append(f"LOW BATTERY: SoC {soc:.1f}%")
    v = sample.get("voltage")
    if v is not None:
        if v < t.min_voltage:
            out.append(f"UNDERVOLTAGE: {v:.2f} V below {t.min_voltage:.2f} V")
        if v > t.max_voltage:
            out.append(f"OVERVOLTAGE: {v:.2f} V above {t.max_voltage:.2f} V")
    i = sample.get("current_ma")
    if i is not None:
        if i > t.max_discharge_ma:
            out.append(f"OVER-CURRENT discharge: {i:.0f} mA")
        if i < -t.max_charge_ma:
            out.append(f"OVER-CURRENT charge: {-i:.0f} mA")
    temp = sample.get("temp_c")
    if temp is not None:
        if temp > t.max_temp_c:
            out.append(f"HIGH TEMPERATURE: {temp:.1f} C")
        if temp < t.min_temp_c:
            out.append(f"LOW TEMPERATURE: {temp:.1f} C - avoid charging")
    soh = sample.get("soh_percent")
    if soh is not None and soh < t.low_soh_percent:
        out.append(f"DEGRADED: SoH {soh:.1f}% below {t.low_soh_percent:.0f}% - consider replacement")
    return out
