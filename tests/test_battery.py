import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from battery_monitor.ocv import soc_from_ocv, ocv_from_soc
from battery_monitor.coulomb import CoulombCounter
from battery_monitor.degradation import DegradationModel
from battery_monitor.alerts import check_alerts
from battery_monitor.simulator import simulate
from battery_monitor.cli import main


class TestOCV(unittest.TestCase):
    def test_endpoints_and_clamp(self):
        self.assertEqual(soc_from_ocv(4.20), 100.0)
        self.assertEqual(soc_from_ocv(3.00), 0.0)
        self.assertEqual(soc_from_ocv(4.50), 100.0)
        self.assertEqual(soc_from_ocv(2.50), 0.0)

    def test_monotonic_and_inverse(self):
        socs = [soc_from_ocv(v / 100) for v in range(300, 421, 5)]
        self.assertEqual(socs, sorted(socs))
        for soc in (0, 20, 50, 80, 100):
            self.assertAlmostEqual(soc_from_ocv(ocv_from_soc(soc)), soc, places=5)

    def test_bad_soc(self):
        with self.assertRaises(ValueError):
            ocv_from_soc(101)


class TestCoulomb(unittest.TestCase):
    def test_discharge_one_hour(self):
        c = CoulombCounter(3000, 100)
        c.update(1000, 3600)  # 1000 mAh out of 3000
        self.assertAlmostEqual(c.soc_percent, 66.667, places=2)
        self.assertAlmostEqual(c.remaining_mah, 2000, places=5)

    def test_charge_and_clamp(self):
        c = CoulombCounter(3000, 95)
        c.update(-1000, 3600)
        self.assertEqual(c.soc_percent, 100.0)
        self.assertEqual(c.charged_mah, 1000)

    def test_cycles(self):
        c = CoulombCounter(2000, 100)
        c.update(2000, 3600); c.update(-2000, 3600)
        self.assertAlmostEqual(c.equivalent_full_cycles, 1.0)

    def test_timestamps(self):
        c = CoulombCounter(3000, 100)
        c.update_at(0, 1000); c.update_at(3600, 1000)
        self.assertAlmostEqual(c.soc_percent, 66.667, places=2)
        with self.assertRaises(ValueError):
            c.update_at(100, 0)

    def test_recalibrate_and_validation(self):
        c = CoulombCounter(3000, 50)
        c.recalibrate_from_ocv(4.20, blend=0.5)
        self.assertEqual(c.soc_percent, 75.0)
        with self.assertRaises(ValueError):
            CoulombCounter(0)
        with self.assertRaises(ValueError):
            c.update(100, -1)


class TestDegradation(unittest.TestCase):
    def test_fresh_and_faded(self):
        m = DegradationModel(3000)
        self.assertEqual(m.soh_percent(0), 100.0)
        self.assertLess(m.soh_percent(500), 90.0)
        self.assertLess(m.soh_percent(500, avg_temp_c=35), m.soh_percent(500))
        self.assertLess(m.soh_percent(0, age_days=365, avg_soc_percent=100),
                        m.soh_percent(0, age_days=365, avg_soc_percent=50))

    def test_eol(self):
        m = DegradationModel(3000)
        eol = m.cycles_until_eol()
        self.assertAlmostEqual(m.soh_percent(eol), 80.0, places=5)
        self.assertLess(m.cycles_until_eol(35), eol)


class TestAlertsAndSim(unittest.TestCase):
    def test_alerts(self):
        a = check_alerts({"soc_percent": 3, "voltage": 2.9, "current_ma": 4000,
                          "temp_c": 55, "soh_percent": 70})
        self.assertEqual(len(a), 5)
        self.assertEqual(check_alerts({"soc_percent": 80, "voltage": 3.9,
                                       "current_ma": 500, "temp_c": 30}), [])

    def test_simulate_moves_soc(self):
        rows, counter = simulate()
        self.assertGreater(len(rows), 50)
        self.assertLess(rows[-1]["soc_percent"], 90)
        self.assertGreater(counter.discharged_mah, 0)
        self.assertGreater(counter.charged_mah, 0)

    def test_cli_ocv_and_health(self):
        self.assertEqual(main(["ocv", "3.75"]), 0)
        self.assertEqual(main(["health", "--cycles", "300"]), 0)
        self.assertEqual(main(["simulate"]), 0)


if __name__ == "__main__":
    unittest.main()
