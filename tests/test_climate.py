import importlib.util, unittest
from datetime import datetime
from pathlib import Path

spec=importlib.util.spec_from_file_location("climate",Path(__file__).parents[1]/"climate_balancer"/"app.py")
app=importlib.util.module_from_spec(spec);spec.loader.exec_module(app)

class ClimateTests(unittest.TestCase):
    def test_celsius_conversion(self):
        self.assertEqual(app.fahrenheit({"state":"20","attributes":{"unit_of_measurement":"°C"}}),68)
    def test_unavailable_temperature(self):
        self.assertIsNone(app.fahrenheit({"state":"unavailable","attributes":{}}))
    def test_default_winter_targets(self):
        cfg=app.options()
        self.assertEqual(cfg["winter_upper_minimum_f"],70)
        self.assertEqual(cfg["winter_night_minimum_f"],65)
    def test_night_window(self):
        self.assertTrue(app.is_night(datetime(2026,12,26,0,5)))
        self.assertTrue(app.is_night(datetime(2026,12,26,22,0)))
        self.assertFalse(app.is_night(datetime(2026,12,26,7,0)))
        self.assertFalse(app.is_night(datetime(2026,12,26,14,30)))
    def test_current_season(self):
        self.assertEqual(app.current_season(datetime(2026,12,26)),"winter")
        self.assertEqual(app.current_season(datetime(2026,7,15)),"summer")
        self.assertEqual(app.current_season(datetime(2026,4,15)),"shoulder")
