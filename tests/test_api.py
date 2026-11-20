"""Actual exported model tests; train first. Illustrative scores test only band boundaries."""
import json
from types import SimpleNamespace
import numpy as np
import pytest
from fastapi.testclient import TestClient
from ml.api import DEFAULT_MODEL, create_app, load_model, risk_response
from ml.contract import CONTRACTS, validate
from ml.src.predict import sensor_frame
from ml.eda import load_ai4i
from iot.simulator import map_row

SAMPLE = json.loads((CONTRACTS / 'examples/sensor-input.json').read_text())


@pytest.fixture(scope='module')
def model():
    return load_model(DEFAULT_MODEL)


@pytest.fixture(scope='module')
def client():
    with TestClient(create_app(DEFAULT_MODEL)) as connection:
        yield connection


def test_health_and_loading(client, model):
    response = client.get('/health')
    assert response.status_code == 200
    data = response.json()
    assert data['model_ready'] is True
    assert data['model_version'] == model.model_version
    assert data['decision_threshold'] == model.threshold


def test_valid_response_and_direct_consistency(client, model):
    frame = load_ai4i(DEFAULT_MODEL.parents[2] / 'data/raw/ai4i2020.csv')
    # Include actual positive and negative labeled records without using labels as inputs.
    for label in [0, 1]:
        for row in frame.loc[frame['Machine failure'] == label].head(3).to_dict('records'):
            payload = map_row(row)
            response = client.post('/predict', json=payload)
            assert response.status_code == 200
            body = response.json()
            validate(body, 'prediction-output')
            assert set(body) == {'predicted_failure', 'model_score', 'risk_level', 'warning', 'model_version'}
            assert body['model_score'] == float(model.predict_proba(sensor_frame(payload))[0, 1])
            assert body['predicted_failure'] == bool(model.predict(sensor_frame(payload))[0])
            assert (body['risk_level'] == 'high') == body['predicted_failure']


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
    assert client.post('/predict', content='{', headers={'content-type':'application/json'}).status_code == 400
    assert client.post('/predict', content='{}', headers={'content-type':'text/plain'}).status_code == 415
    assert client.post('/predict', content=' '*16385, headers={'content-type':'application/json'}).status_code == 413
    for value in [float('nan'), float('inf')]:
        response = client.post('/predict', content=json.dumps(dict(SAMPLE, torque_nm=value)),
                               headers={'content-type':'application/json'})
        assert response.status_code == 422
    assert client.get('/missing').status_code == 404
    assert client.get('/missing').json()['error']['code'] == 'NOT_FOUND'


def test_missing_model(tmp_path):
    with TestClient(create_app(tmp_path / 'missing.joblib')) as c:
        assert c.get('/health').json()['model_ready'] is False
        assert c.post('/predict', json=SAMPLE).status_code == 503
        assert c.post('/predict', json=SAMPLE).json()['error']['code'] == 'MODEL_NOT_READY'


def test_corrupt_model_rejected_before_deserialization(tmp_path):
    path = tmp_path / 'broken.joblib'
    path.write_bytes(b'invalid model bytes')
    path.with_suffix('.metadata.json').write_bytes(DEFAULT_MODEL.with_suffix('.metadata.json').read_bytes())
    with TestClient(create_app(path)) as c:
        assert not c.get('/health').json()['model_ready']
        assert c.post('/predict', json=SAMPLE).status_code == 503


def test_inference_error_fails_unavailable(model):
    with TestClient(create_app(DEFAULT_MODEL)) as c:
        c.app.state.model = SimpleNamespace(predict_proba=lambda X: np.array([[np.nan, np.nan]]))
        assert c.post('/predict', json=SAMPLE).status_code == 503
        assert not c.get('/health').json()['model_ready']


def test_risk_boundaries_are_presentation_policy():
    for score, level in [(0.1, 'low'), (0.2, 'medium'), (0.4, 'high')]:
        # Explicitly illustrative boundary fixture, not a measured model output.
        model = SimpleNamespace(threshold=0.4, model_version='test-fixture',
                                predict_proba=lambda X: np.array([[1-score, score]]))
        assert risk_response(model, SAMPLE)['risk_level'] == level
