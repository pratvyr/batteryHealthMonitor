# Report — battery-health-monitor — 2026-12-30

Track: electronics / embedded. Author: Prat (2nd-year BTech ECE, DTU).

## Objective

Build the host logic (and a matching ESP32 sketch) for tracking a 1S
Li-ion cell's state of charge and health: coulomb counting, OCV-based
recalibration, cycle counting, a degradation estimate, and alerts —
with tests, and without pretending any of it was measured on hardware.

## How it works

- `battery_monitor/ocv.py` — generic 1S OCV table (3.0–4.2 V),
  linear interpolation both ways, clamped at the ends.
- `battery_monitor/coulomb.py` — integrates current (positive =
  discharging) into SoC, tracks charged/discharged mAh and equivalent
  full cycles (throughput / 2·capacity), supports timestamped samples
  and blended OCV recalibration.
- `battery_monitor/degradation.py` — SoH from linear cycle fade
  (0.03 %/EFC at 25 °C) + calendar fade, temperature factor doubling
  per +10 °C, storage-SoC factor; EOL at 80 % SoH.
- `battery_monitor/alerts.py` — threshold checks over one sample.
- `battery_monitor/simulator.py` — fixed profile, V = OCV(SoC) − I·R
  (80 mΩ assumed). Generated `examples/sample_log.csv`.
- `battery_monitor/cli.py` — `simulate`, `analyse` (CSV replay),
  `ocv`, `health`.
- `firmware/battery_monitor.ino` — ESP32 sketch, 1 Hz JSON over
  serial. **Not hardware-validated**: no board was connected; ADC
  scaling, shunt and amp gain are placeholders needing calibration.

## Tests actually run

`python3 -m unittest discover -s tests` on 2026-12-30 (Python 3.12):
**13 tests, OK** (0.007 s). Coverage: OCV endpoints/clamping/
monotonicity/inverse, coulomb discharge/charge/clamp/cycles/
timestamps/recalibration/validation, degradation fade ordering and
EOL consistency, all five alert types, simulator charge movement,
CLI commands. The first run caught a real bug (`usable_capacity_mah`
argument mismatch in the `health` command), fixed and re-run green.

Sample CLI runs (simulate / ocv / health / analyse) were executed for
real; outputs are quoted in README.md. No benchmarks are claimed.

## Honest limitations

- Firmware untested on hardware; current sensing as sketched would
  need an INA219 or a calibrated amp, plus zero-offset calibration.
- OCV and degradation numbers are textbook/round-number values, not
  fitted to a cell. SoH output is illustrative.
- Rectangular integration; no Kalman filtering; single cell only.

## Next steps

1. Flash the sketch, calibrate against a multimeter and a known load.
2. Log a full real discharge and compare coulomb SoC vs rested OCV.
3. Replace the ADC current guess with an INA219 over I2C.
