"""Battery health monitor: host-side logic for the ESP32 sketch in firmware/."""
from .ocv import soc_from_ocv, ocv_from_soc
from .coulomb import CoulombCounter
from .degradation import DegradationModel
__all__ = ["soc_from_ocv", "ocv_from_soc", "CoulombCounter", "DegradationModel"]
__version__ = "0.1.0"
