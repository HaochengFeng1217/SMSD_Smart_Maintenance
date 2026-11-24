"""API checks with a fitted test model and an optional real dataset integration check."""
from hashlib import sha256
from importlib.metadata import version
import json
import os
from types import SimpleNamespace
import joblib
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from ml import api
from ml.api import DEFAULT_MODEL, ROOT, create_app, load_model, risk_response
from ml.contract import CONTRACTS, validate
from ml.src.predict import FailureRiskModel, sensor_frame
from ml.src.train import make_pipeline
from ml.eda import TARGET, load_ai4i
from iot.simulator import map_row

SAMPLE = json.loads((CONTRACTS / 'examples/sensor-input.json').read_text())


@pytest.fixture(scope='module')
def artifact(tmp_path_factory):
    """Create a trusted artifact using small, labeled, synthetic inputs for mechanics tests."""
    frames = [sensor_frame(dict(SAMPLE, type=product_type, torque_nm=torque))
              for torque in (25.0, 55.0) for product_type in ('L', 'M', 'H')]
    pipeline = make_pipeline('random_forest', derived=True)
    pipeline.fit(pd.concat(frames, ignore_index=True), [0, 0, 0, 1, 1, 1])
    model = FailureRiskModel(pipeline, 0.4, 'fitted-api-test-fixture')
    path = tmp_path_factory.mktemp('api-model') / 'test.joblib'
    joblib.dump(model, path)
    metadata = {
        'model_sha256': sha256(path.read_bytes()).hexdigest(),
        'packages': {package: version(package) for package in ('numpy', 'pandas', 'scikit-learn', 'joblib')},
        'threshold': model.threshold,
        'model_version': model.model_version,
    }
    path.with_suffix('.metadata.json').write_text(json.dumps(metadata))
    return path


@pytest.fixture(scope='module')
def model(artifact):
    return load_model(artifact)


@pytest.fixture(scope='module')
def client(artifact):
    with TestClient(create_app(artifact)) as connection:
        yield connection


def test_health_and_loading(client, model):
    response = client.get('/health')
    assert response.status_code == 200
    data = response.json()
    assert data['model_ready'] is True
    assert data['model_version'] == model.model_version
    assert data['decision_threshold'] == model.threshold


def assert_prediction(client, model, payload):
    response = client.post('/predict', json=payload)
    assert response.status_code == 200
    body = response.json()
    validate(body, 'prediction-output')
    assert set(body) == {'predicted_failure', 'model_score', 'risk_level', 'warning', 'model_version'}
    inputs = sensor_frame(payload)
    assert body['model_score'] == float(model.predict_proba(inputs)[0, 1])
    assert body['predicted_failure'] == bool(model.predict(inputs)[0])
    assert (body['risk_level'] == 'high') == body['predicted_failure']
    return body['predicted_failure']


def test_valid_response_and_direct_consistency(client, model):
    flags = {assert_prediction(client, model, dict(SAMPLE, torque_nm=torque)) for torque in (25, 55)}
    assert flags == {False, True}


@pytest.mark.skipif(os.environ.get('SMSD_TEST_REAL_MODEL') != '1',
                    reason='enable with SMSD_TEST_REAL_MODEL=1 after regenerating the model')
def test_real_artifact_and_csv_consistency():
    csv = ROOT / 'data/raw/ai4i2020.csv'
    missing = [p.relative_to(ROOT).as_posix() for p in
               (csv, DEFAULT_MODEL, DEFAULT_MODEL.with_suffix('.metadata.json')) if not p.is_file()]
    if missing:
        pytest.fail(f'Missing {", ".join(missing)}. Follow ml/README.md and run python -m ml.src.train.')
    model = load_model(DEFAULT_MODEL)
    frame = load_ai4i(csv)
    with TestClient(create_app(DEFAULT_MODEL)) as client:
        assert client.get('/health').json()['model_ready'] is True
        for label in (0, 1):
            rows = frame.loc[frame[TARGET] == label].head(3).to_dict('records')
            assert len(rows) == 3, f'Expected at least three CSV rows with label {label}'
            for row in rows:
                assert_prediction(client, model, map_row(row))


@pytest.mark.parametrize('field', list(SAMPLE))
def test_missing_fields(client, field):
    payload = {k: v for k, v in SAMPLE.items() if k != field}
    assert client.post('/predict', json=payload).status_code == 422


@pytest.mark.parametrize('field,value', [
    ('torque_nm', '40'), ('torque_nm', True), ('tool_wear_min', -1),
    ('air_temperature_k', 0), ('process_temperature_k', -1), ('rotational_speed_rpm', -1),
    ('type', 'X'), ('type', 3), ('device_id', 'bad/id'), ('timestamp_utc', '2026-02-30T00:00:00Z'),
    ('timestamp_utc', '2026-11-20T12:00:00+01:00'), ('torque_nm', None), ('device_id', 5),
])
def test_invalid_types_and_values(client, field, value):
    response = client.post('/predict', json=dict(SAMPLE, **{field: value}))
    assert response.status_code == 422
    assert response.json()['error']['code'] == 'INVALID_INPUT'


@pytest.mark.parametrize('extra', ['Machine failure', 'TWF', 'UDI', 'air_temperature'])
def test_extra_and_leaking_fields_rejected(client, extra):
    assert client.post('/predict', json=dict(SAMPLE, **{extra: 1})).status_code == 422


def test_invalid_json_media_and_size(client):
    for body in ('{', '{"type":"é"}'.encode('latin-1')):
        response = client.post('/predict', content=body, headers={'content-type': 'application/json'})
        assert response.status_code == 400
        assert response.json()['error']['code'] == 'INVALID_JSON'
    assert client.post('/predict', content='{}', headers={'content-type':'text/plain'}).status_code == 415
    assert client.post('/predict', content=' '*16385, headers={'content-type':'application/json'}).status_code == 413
    for value in [float('nan'), float('inf')]:
        response = client.post('/predict', content=json.dumps(dict(SAMPLE, torque_nm=value)),
                               headers={'content-type':'application/json'})
        assert response.status_code == 422
    assert client.get('/missing').status_code == 404
    assert client.get('/missing').json()['error']['code'] == 'NOT_FOUND'


def test_openapi_and_method_error(client):
    responses = client.get('/openapi.json').json()['paths']['/predict']['post']['responses']
    assert set(responses) == {'200', '400', '413', '415', '422', '503'}
    assert responses['422']['content']['application/json']['schema']['$ref'].endswith('/ErrorResponse')
    response = client.get('/predict')
    assert response.status_code == 405
    assert response.headers['allow'] == 'POST'
    assert response.json()['error']['code'] == 'METHOD_NOT_ALLOWED'


def test_missing_model(tmp_path):
    with TestClient(create_app(tmp_path / 'missing.joblib')) as c:
        assert c.get('/health').json()['model_ready'] is False
        assert c.post('/predict', json=SAMPLE).status_code == 503
        assert c.post('/predict', json=SAMPLE).json()['error']['code'] == 'MODEL_NOT_READY'


def test_corrupt_model_rejected_before_deserialization(tmp_path, artifact, monkeypatch):
    path = tmp_path / 'broken.joblib'
    path.write_bytes(b'invalid model bytes')
    path.with_suffix('.metadata.json').write_bytes(artifact.with_suffix('.metadata.json').read_bytes())

    def unexpected_load(*args, **kwargs):
        pytest.fail('A failed checksum must stop model deserialization')

    monkeypatch.setattr(api.joblib, 'load', unexpected_load)
    with TestClient(create_app(path)) as c:
        assert not c.get('/health').json()['model_ready']
        assert c.post('/predict', json=SAMPLE).status_code == 503


def test_prediction_recovers_after_request_error(client, monkeypatch):
    def unavailable_prediction(*args, **kwargs):
        raise ValueError('Simulated per-request inference error')

    with monkeypatch.context() as patch:
        patch.setattr(api, 'risk_response', unavailable_prediction)
        response = client.post('/predict', json=SAMPLE)
        assert response.status_code == 503
        assert response.json()['error']['code'] == 'INFERENCE_FAILED'
    assert client.get('/health').json()['model_ready'] is True
    assert client.post('/predict', json=SAMPLE).status_code == 200


def test_risk_boundaries_are_presentation_policy():
    for score, level in [(0.1, 'low'), (0.2, 'medium'), (0.4, 'high')]:
        # Explicitly illustrative boundary fixture, not a measured model output.
        model = SimpleNamespace(threshold=0.4, model_version='test-fixture',
                                predict_proba=lambda X: np.array([[1-score, score]]))
        assert risk_response(model, SAMPLE)['risk_level'] == level
