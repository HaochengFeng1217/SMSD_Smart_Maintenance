"""Local FastAPI adapter around the trusted Phase 2 threshold-aware pipeline."""
from contextlib import asynccontextmanager
import hashlib
from importlib.metadata import version
from io import BytesIO
import json
import logging
import math
import os
from pathlib import Path
from typing import Literal
import joblib
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from ml.contract import CONTRACTS, validate
from ml.src.predict import FailureRiskModel, sensor_frame

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL = ROOT / 'ml/models/phase2_pipeline.joblib'
LOGGER = logging.getLogger(__name__)


class SensorInput(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid', allow_inf_nan=False)
    device_id: str = Field(min_length=1, pattern=r'^[A-Za-z0-9_-]+$')
    timestamp_utc: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$')
    type: Literal['L', 'M', 'H']
    air_temperature_k: float = Field(gt=0, description='Kelvin (K)')
    process_temperature_k: float = Field(gt=0, description='Kelvin (K)')
    rotational_speed_rpm: float = Field(ge=0, description='rpm')
    torque_nm: float = Field(ge=0, description='Nm')
    tool_wear_min: float = Field(ge=0, description='min')

    @model_validator(mode='after')
    def checked_in_contract(self):
        validate(self.model_dump())
        return self


class PredictionOutput(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid', allow_inf_nan=False)
    predicted_failure: bool
    model_score: float = Field(ge=0, le=1)
    risk_level: Literal['low', 'medium', 'high']
    warning: str = Field(min_length=1)
    model_version: str = Field(min_length=1)


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


def error(code, message, status, headers=None):
    return JSONResponse({'error': {'code': code, 'message': message}}, status_code=status, headers=headers)


class PredictBodyLimit:
    """Bound request bodies before JSON parsing, including chunked requests."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or scope['path'] != '/predict' or scope['method'] != 'POST':
            return await self.app(scope, receive, send)
        headers = dict(scope['headers'])
        if headers.get(b'content-type', b'').split(b';')[0].strip().lower() != b'application/json':
            return await error('UNSUPPORTED_MEDIA_TYPE', 'Use application/json.', 415)(scope, receive, send)
        body = bytearray()
        while True:
            message = await receive()
            if message['type'] == 'http.disconnect':
                return
            body.extend(message.get('body', b''))
            if len(body) > 16384:
                return await error('PAYLOAD_TOO_LARGE', 'Maximum payload is 16 KiB.', 413)(scope, receive, send)
            if not message.get('more_body', False):
                break
        delivered = False
        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {'type': 'http.request', 'body': bytes(body), 'more_body': False}
            return await receive()
        await self.app(scope, replay, send)


def load_model(path):
    """Check local export metadata before unpickling; never load untrusted artifacts."""
    path = Path(path)
    metadata = json.loads(path.with_suffix('.metadata.json').read_text())
    artifact = path.read_bytes()
    if hashlib.sha256(artifact).hexdigest() != metadata['model_sha256']:
        raise ValueError('Model checksum mismatch')
    for package, expected in metadata['packages'].items():
        if version(package) != expected:
            raise ValueError(f'Model environment mismatch: {package}')
    model = joblib.load(BytesIO(artifact))
    if not isinstance(model, FailureRiskModel) or not math.isfinite(model.threshold) or not 0 < model.threshold <= 1:
        raise ValueError('Invalid model wrapper or threshold')
    if not isinstance(model.model_version, str) or not model.model_version.strip():
        raise ValueError('Invalid model version')
    if model.threshold != metadata['threshold'] or model.model_version != metadata['model_version']:
        raise ValueError('Model metadata mismatch')
    if not np.array_equal(model.pipeline.classes_, [0, 1]):
        raise ValueError('Model must provide scores for classes 0 and 1 in that order')
    fixture = json.loads((CONTRACTS / 'examples/sensor-input.json').read_text())
    scores = model.predict_proba(sensor_frame(fixture))
    if scores.shape != (1, 2) or not np.isfinite(scores).all() or not ((scores >= 0) & (scores <= 1)).all():
        raise ValueError('Invalid model scores')
    return model


def risk_response(model, payload):
    score = float(model.predict_proba(sensor_frame(payload))[0, 1])
    if not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError('Invalid inference score')
    level = 'high' if score >= model.threshold else 'medium' if score >= model.threshold / 2 else 'low'
    warnings = {
        'high': 'Classifier flagged current-record failure; review for inspection. Score is uncalibrated.',
        'medium': 'Intermediate classifier score; review sensor readings. Score is uncalibrated.',
        'low': 'No failure flag from this model; this does not guarantee normal operation.',
    }
    result = {'predicted_failure': bool(score >= model.threshold), 'model_score': score,
              'risk_level': level, 'warning': warnings[level], 'model_version': model.model_version}
    validate(result, 'prediction-output')
    return result


def create_app(model_path=None):
    path = Path(model_path or os.environ.get('SMSD_MODEL_PATH', str(DEFAULT_MODEL))).expanduser().resolve()

    @asynccontextmanager
    async def lifespan(app):
        app.state.model = None
        app.state.model_error = 'MODEL_NOT_READY'
        try:
            app.state.model = load_model(path)
            app.state.model_error = None
        except Exception:
            LOGGER.exception('Trusted local model could not be loaded')
        yield
        app.state.model = None

    app = FastAPI(title='SMSD Smart Maintenance', version='1.0.0', lifespan=lifespan)
    app.add_middleware(PredictBodyLimit)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        malformed = any(e['type'] == 'json_invalid' for e in exc.errors())
        if malformed:
            return error('INVALID_JSON', 'Malformed JSON.', 400)
        # Never echo raw values (including NaN) or internal exception objects.
        fields = sorted({item['loc'][1] for item in exc.errors()
                         if len(item['loc']) > 1 and item['loc'][1] in SensorInput.model_fields})
        guidance = 'See /docs for required fields, types and units.'
        if fields:
            guidance = f'Check {", ".join(fields)}. {guidance}'
        return error('INVALID_INPUT', guidance, 422)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request, exc):
        if exc.status_code == 400:
            return error('INVALID_JSON', 'Malformed JSON.', 400)
        if exc.status_code == 404:
            return error('NOT_FOUND', 'Unknown endpoint.', 404)
        if exc.status_code == 405:
            return error('METHOD_NOT_ALLOWED', 'Unsupported HTTP method.', 405, headers=exc.headers)
        if exc.status_code == 503:
            return error(str(exc.detail), 'Prediction unavailable. Check /health and server logs.', 503)
        return error('HTTP_ERROR', 'Request could not be completed.', exc.status_code, headers=exc.headers)

    @app.get('/health')
    def health():
        model = app.state.model
        return {'status': 'ready' if model is not None else 'unavailable', 'model_ready': model is not None,
                'model_version': model.model_version if model else None,
                'decision_threshold': model.threshold if model else None,
                'risk_thresholds': {'medium': model.threshold / 2, 'high': model.threshold} if model else None,
                'score_semantics': 'Uncalibrated classifier score, not a real-world failure probability.',
                'error_code': app.state.model_error}

    @app.post('/predict', response_model=PredictionOutput, responses={
        400: {'model': ErrorResponse, 'description': 'Malformed JSON'},
        413: {'model': ErrorResponse, 'description': 'Payload exceeds 16 KiB'},
        415: {'model': ErrorResponse, 'description': 'Expected application/json'},
        422: {'model': ErrorResponse, 'description': 'Invalid sensor input'},
        503: {'model': ErrorResponse, 'description': 'Prediction unavailable'},
    })
    def predict(payload: SensorInput):
        model = app.state.model
        if model is None:
            raise HTTPException(503, 'MODEL_NOT_READY')
        try:
            return risk_response(model, payload.model_dump())
        except Exception:
            LOGGER.exception('Inference failed')
            # This prediction failed. The startup-verified artifact stays available
            # to later requests, which may supply different measurements.
            raise HTTPException(503, 'INFERENCE_FAILED')

    return app


app = create_app()
