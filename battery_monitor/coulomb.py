"""Coulomb counting: integrate current over time to track charge.

Sign convention used everywhere in this project:
  current_ma > 0  -> discharging (charge leaving the cell)
  current_ma < 0  -> charging
"""
from dataclasses import dataclass, field


@dataclass
class CoulombCounter:
    capacity_mah: float
    soc_percent: float = 100.0
    charge_throughput_mah: float = 0.0   # total |charge| moved, both ways
    discharged_mah: float = 0.0
    charged_mah: float = 0.0
    _last_ts: float | None = field(default=None, repr=False)

    def __post_init__(self):
        if self.capacity_mah <= 0:
            raise ValueError("capacity_mah must be positive")
        if not 0.0 <= self.soc_percent <= 100.0:
            raise ValueError("soc_percent must be between 0 and 100")

    @property
    def remaining_mah(self) -> float:
        return self.capacity_mah * self.soc_percent / 100.0

    @property
    def equivalent_full_cycles(self) -> float:
        """One EFC = moving capacity_mah out and back in again."""
        return self.charge_throughput_mah / (2.0 * self.capacity_mah)

    def update(self, current_ma: float, dt_seconds: float) -> float:
        """Integrate one sample. Returns new SoC %."""
        if dt_seconds < 0:
            raise ValueError("dt_seconds cannot be negative")
        delta_mah = current_ma * dt_seconds / 3600.0  # mA * h
        self.charge_throughput_mah += abs(delta_mah)
        if delta_mah >= 0:
            self.discharged_mah += delta_mah
        else:
            self.charged_mah += -delta_mah
        self.soc_percent -= 100.0 * delta_mah / self.capacity_mah
        self.soc_percent = min(100.0, max(0.0, self.soc_percent))
        return self.soc_percent

    def update_at(self, timestamp_s: float, current_ma: float) -> float:
        """Like update(), but dt comes from consecutive timestamps.

        The first call only records the timestamp (no interval yet).
        Trapezoidal integration would be nicer; rectangular is fine
        for the 1 Hz samples the firmware sketch sends.
        """
        if self._last_ts is None:
            self._last_ts = timestamp_s
            return self.soc_percent
        dt = timestamp_s - self._last_ts
        if dt < 0:
            raise ValueError("timestamps must not go backwards")
        self._last_ts = timestamp_s
        return self.update(current_ma, dt)

    def recalibrate_from_ocv(self, rested_voltage: float, blend: float = 0.5) -> float:
        """Nudge SoC toward the OCV estimate when the cell has rested.

        blend=1 trusts OCV completely, blend=0 ignores it. Coulomb
        counting drifts (sensor offset, capacity fade), OCV is noisy
        under load, so a partial blend at rest is the usual compromise.
        """
        from .ocv import soc_from_ocv
        if not 0.0 <= blend <= 1.0:
            raise ValueError("blend must be between 0 and 1")
        ocv_soc = soc_from_ocv(rested_voltage)
        self.soc_percent += blend * (ocv_soc - self.soc_percent)
        return self.soc_percent
