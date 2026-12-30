"""Simple capacity-fade model. Educational, not fitted to real cell data.

Two terms, both deliberately simple so the numbers stay explainable:
  cycle fade    : linear in equivalent full cycles, faster when hot
  calendar fade : linear in days, faster when hot and stored full

Defaults are round numbers in the ballpark often quoted for consumer
Li-ion (roughly 20% loss after ~500-800 full cycles). Do not use this
to predict a real pack's life.
"""
from dataclasses import dataclass


@dataclass
class DegradationModel:
    rated_capacity_mah: float
    fade_per_cycle_pct: float = 0.03     # % of rated capacity per EFC at 25 C
    calendar_fade_pct_per_day: float = 0.005
    eol_soh_percent: float = 80.0        # usual "end of life" threshold

    def __post_init__(self):
        if self.rated_capacity_mah <= 0:
            raise ValueError("rated_capacity_mah must be positive")
        if self.fade_per_cycle_pct < 0 or self.calendar_fade_pct_per_day < 0:
            raise ValueError("fade rates cannot be negative")

    @staticmethod
    def temperature_factor(temp_c: float) -> float:
        """Rough rule of thumb: degradation roughly doubles per +10 C."""
        return 2.0 ** ((temp_c - 25.0) / 10.0)

    def soh_percent(self, equivalent_full_cycles: float, age_days: float = 0.0,
                    avg_temp_c: float = 25.0, avg_soc_percent: float = 50.0) -> float:
        if equivalent_full_cycles < 0 or age_days < 0:
            raise ValueError("cycles and age cannot be negative")
        tf = self.temperature_factor(avg_temp_c)
        cycle_loss = self.fade_per_cycle_pct * equivalent_full_cycles * tf
        # storing near full ages a cell faster; scale 0.5x at 0% to 1.5x at 100%
        soc_factor = 0.5 + avg_soc_percent / 100.0
        calendar_loss = self.calendar_fade_pct_per_day * age_days * tf * soc_factor
        return max(0.0, 100.0 - cycle_loss - calendar_loss)

    def usable_capacity_mah(self, equivalent_full_cycles: float = 0.0, **kwargs) -> float:
        return (self.rated_capacity_mah
                * self.soh_percent(equivalent_full_cycles, **kwargs) / 100.0)

    def cycles_until_eol(self, avg_temp_c: float = 25.0) -> float:
        """EFC at which cycle fade alone crosses the EOL threshold."""
        rate = self.fade_per_cycle_pct * self.temperature_factor(avg_temp_c)
        if rate <= 0:
            return float("inf")
        return (100.0 - self.eol_soh_percent) / rate
