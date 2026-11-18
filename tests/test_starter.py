import http.client
import json
import threading
import unittest
from http.server import HTTPServer
from ml.contract import CONTRACTS, validate
from ml.predict_api import Handler
from iot.simulator import map_row

SAMPLE = json.loads((CONTRACTS / "examples/sensor-input.json").read_text())


class ContractTests(unittest.TestCase):
    def test_fixtures(self):
        validate(SAMPLE)
        validate(json.loads((CONTRACTS / "examples/prediction-output.example.json").read_text()), "prediction-output")

    def test_invalid_inputs(self):
        mutations = [("type", "X"), ("device_id", "bad/id"), ("timestamp_utc", "2026-02-30T00:00:00Z"), ("torque_nm", True), ("torque_nm", float("nan")), ("torque_nm", 10**400), ("tool_wear_min", -1), ("air_temperature_k", 0)]
        for key, value in mutations:
            payload = dict(SAMPLE, **{key: value})
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                validate(payload)
        for payload in [[], dict(SAMPLE, label=1), {k:v for k,v in SAMPLE.items() if k != "type"}]:
            with self.assertRaises(ValueError):
                validate(payload)

    def test_csv_mapping_drops_labels(self):
        row = {"Type":"L", "Air temperature [K]":"298.1", "Process temperature [K]":"308.6", "Rotational speed [rpm]":"1550", "Torque [Nm]":"40", "Tool wear [min]":"120", "Machine failure":"1", "TWF":"1", "UDI":"1"}
        self.assertEqual(map_row(row, timestamp_utc=SAMPLE["timestamp_utc"]), SAMPLE)


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, method, path, body=None, content_type="application/json"):
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=3)
        try:
            connection.request(method, path, body, {"Content-Type":content_type})
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def test_health_and_no_fabricated_prediction(self):
        status, health = self.request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertFalse(health["model_ready"])
        status, body = self.request("POST", "/predict", json.dumps(SAMPLE))
        self.assertEqual(status, 503)
        self.assertEqual(body["error"]["code"], "MODEL_NOT_READY")
        self.assertNotIn("model_score", body)

    def test_request_errors(self):
        for payload, content_type, expected in [("{", "application/json",400), ("{}","application/json",422), (json.dumps(SAMPLE),"text/plain",415), (" "*16385,"application/json",413)]:
            with self.subTest(expected=expected):
                status, _ = self.request("POST", "/predict", payload, content_type)
                self.assertEqual(status, expected)
        self.assertEqual(self.request("GET", "/missing")[0], 404)


if __name__ == "__main__":
    unittest.main()
