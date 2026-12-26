import importlib.util, json, shutil, subprocess, tempfile, unittest
from pathlib import Path

try:
    spec=importlib.util.spec_from_file_location("architect",Path(__file__).parents[1]/"home_architect"/"app.py")
    app=importlib.util.module_from_spec(spec);spec.loader.exec_module(app)
except ModuleNotFoundError: app=None

@unittest.skipIf(app is None,"aiohttp not installed")
class ArchitectTests(unittest.TestCase):
    def test_energy_question_selects_smarthub_context(self):
        states=[{"entity_id":"sensor.smarthub_usage","state":"10","attributes":{"friendly_name":"NOVEC usage","unit_of_measurement":"kWh"}},{"entity_id":"light.kitchen","state":"on","attributes":{}}]
        selected=app.select_context(states,"Why is my electricity cost missing?",50)
        self.assertEqual([x["entity_id"] for x in selected],["sensor.smarthub_usage"])
    def test_context_limit(self):
        states=[{"entity_id":"sensor.solar_%s"%i,"state":"1","attributes":{}} for i in range(10)]
        self.assertEqual(len(app.select_context(states,"solar",3)),3)
    def test_change_request_is_queued(self):
        self.assertTrue(app.change_request("create an automation for the upstairs fan"))
        self.assertFalse(app.change_request("why is solar production low?"))
    def test_account_like_numbers_are_redacted(self):
        self.assertEqual(app.redact("NOVEC 6555863001"),"NOVEC [redacted]")

    def test_browser_uses_explicit_dom_references_and_ingress_path(self):
        self.assertIn("document.getElementById('form')",app.PAGE)
        self.assertIn("formEl.addEventListener('submit'",app.PAGE)
        self.assertIn("basePath+'api/'+name",app.PAGE)
        self.assertIn("overflow-wrap:anywhere",app.PAGE)
        self.assertIn("escapeHtml",app.PAGE)
        self.assertNotIn("form.onsubmit",app.PAGE)

    @unittest.skipUnless(shutil.which("node"),"node is not installed")
    def test_generated_browser_script_has_valid_javascript(self):
        script=app.PAGE.split("<script>",1)[1].split("</script>",1)[0]
        result=subprocess.run(["node","--check"],input=script,text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_saved_options_are_clamped_to_cpu_safe_limits(self):
        original=app.OPTIONS
        try:
            with tempfile.NamedTemporaryFile(mode="w",delete=False) as handle:
                json.dump({"max_history_messages":40,"max_context_entities":200,"num_ctx":16384,"num_predict":5000},handle)
                path=handle.name
            app.OPTIONS=Path(path)
            cfg=app.options()
            self.assertEqual(cfg["max_history_messages"],24)
            self.assertEqual(cfg["max_context_entities"],40)
            self.assertEqual(cfg["num_ctx"],8192)
            self.assertEqual(cfg["num_predict"],2048)
        finally:
            app.OPTIONS=original
            Path(path).unlink(missing_ok=True)

    def test_climate_context_includes_setpoints_and_actions(self):
        states=[{
            "entity_id":"climate.nest_nest",
            "state":"cool",
            "attributes":{
                "friendly_name":"Nest",
                "current_temperature":74,
                "temperature":75,
                "hvac_action":"idle",
                "fan_mode":"auto",
                "current_humidity":48,
                "temperature_unit":"°F",
            },
        }]
        selected=app.select_context(states,"Upper floor exceeds the 75F cooling target",10)
        self.assertEqual(len(selected),1)
        row=selected[0]
        self.assertEqual(row["current_temperature"],74)
        self.assertEqual(row["target_temperature"],75)
        self.assertEqual(row["hvac_action"],"idle")
        self.assertEqual(row["fan_mode"],"auto")
        self.assertEqual(row["current_humidity"],48)

    def test_followup_proceed_carries_forward_domain_context(self):
        recent=[{"role":"user","content":"Run a monitored 10-15 minute circulation trial for the upper floor"}]
        query=app.effective_context_query("proceed",recent)
        self.assertIn("circulation trial",query)
        self.assertIn("proceed",query)
        self.assertTrue(app.is_climate_query(query))

    def test_climate_diagnostics_computes_spread_and_thermostat_summary(self):
        states=[
            {"entity_id":"sensor.upper_temp","state":"77.0","attributes":{"device_class":"temperature","unit_of_measurement":"°F","friendly_name":"Second Floor Temp"}},
            {"entity_id":"sensor.lower_temp","state":"68.5","attributes":{"device_class":"temperature","unit_of_measurement":"°F","friendly_name":"Ground Temp"}},
            {"entity_id":"climate.nest_nest","state":"cool","attributes":{"current_temperature":74,"temperature":75,"hvac_action":"cooling","fan_mode":"on"}},
        ]
        summary=app.climate_diagnostics(states,{})
        self.assertIn("max_floor_spread: 8.5",summary)
        self.assertIn("target=75",summary)
        self.assertIn("action=cooling",summary)
        self.assertIn("fan=on",summary)

    def test_single_inference_lock_exists(self):
        self.assertIsNotNone(app.inference_lock)

    def test_root_ingress_api_routes_are_registered(self):
        resources=[resource.canonical for resource in app.app.router.resources()]
        self.assertIn("/api/history",resources)
        self.assertIn("/api/issues",resources)
        self.assertIn("/api/chat",resources)
