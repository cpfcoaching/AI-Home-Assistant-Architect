import importlib.util
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

spec = importlib.util.spec_from_file_location("app", Path(__file__).parents[1] / "solar_sentinel" / "app.py")
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


BASE_CFG = {
    "stale_after_minutes": 30,
    "low_production_threshold_w": 100,
    "peer_watch_ratio": 0.75,
    "peer_critical_ratio": 0.5,
    "minimum_peer_power_w": 50,
    "anomaly_persistence_minutes": 15,
}
DAYLIGHT_CONTEXT = {"daylight": True}


class HealthTests(unittest.TestCase):
    def test_unavailable_is_critical(self):
        score, symptoms, *_ = app.assess(
            {"entity_id": "sensor.pvs6_inv_1_power", "state": "unavailable", "attributes": {}},
            BASE_CFG,
            DAYLIGHT_CONTEXT,
            None,
            datetime.now(timezone.utc),
        )
        self.assertEqual(score, 20)
        self.assertEqual(symptoms, ["Telemetry unavailable"])

    def test_nominal_energy_sensor(self):
        score, symptoms, *_ = app.assess(
            {"entity_id": "sensor.pvs6_energy", "state": "42", "attributes": {"device_class": "energy", "unit_of_measurement": "kWh"}},
            BASE_CFG,
            DAYLIGHT_CONTEXT,
            None,
            datetime.now(timezone.utc),
        )
        self.assertEqual(score, 100)
        self.assertEqual(symptoms, [])

    def test_stale_sensor_is_scored_without_crashing(self):
        now = datetime.now(timezone.utc)
        stale = (now - timedelta(minutes=45)).isoformat()
        score, symptoms, *_ = app.assess(
            {"entity_id": "sensor.pvs6_inverter_1_power", "state": "420", "last_updated": stale, "attributes": {"device_class": "power", "unit_of_measurement": "W"}},
            BASE_CFG,
            DAYLIGHT_CONTEXT,
            None,
            now,
        )
        self.assertEqual(score, 65)
        self.assertIn("Telemetry stale for 45 minutes", symptoms)
