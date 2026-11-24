"""Send independent demo requests to the Smart Maintenance prediction API."""

import argparse
import json
from pathlib import Path
import time

import httpx

from iot.simulator import map_row
from ml.contract import CONTRACTS, validate
from ml.eda import TARGET, load_ai4i

DEFAULT_CSV = Path(__file__).resolve().parents[1] / 'data/raw/ai4i2020.csv'


def demo_requests(csv_path, limit):
    if csv_path is None:
        fixture = json.loads((CONTRACTS / 'examples/sensor-input.json').read_text())
        return [('illustrative contract fixture', fixture)]

    frame = load_ai4i(csv_path)
    # Include a labeled failure when possible. Labels never enter the HTTP request.
    positive = frame.index[frame[TARGET] == 1][:1]
    spread = range(0, len(frame), max(1, len(frame) // limit))
    indices = list(dict.fromkeys([0, *positive, *spread]))[:limit]
    return [
        (f'AI4I CSV row position {index}', map_row(frame.iloc[index].to_dict()))
        for index in indices
    ]


def run_demo(url, requests, delay):
    with httpx.Client(base_url=url, timeout=5) as client:
        health = client.get('/health')
        health.raise_for_status()
        status = health.json()
        print('HEALTH', json.dumps(status))
        if not status.get('model_ready'):
            raise ValueError('API model is unavailable. Check the server logs and model files.')

        for offset, (source, payload) in enumerate(requests):
            if offset and delay:
                time.sleep(delay)
            response = client.post('/predict', json=payload)
            response.raise_for_status()
            prediction = response.json()
            validate(prediction, 'prediction-output')
            print(json.dumps({'source': source, 'request': payload, 'response': prediction}))

        invalid = client.post('/predict', json=dict(requests[-1][1], torque_nm=-1))
        if invalid.status_code != 422 or invalid.json().get('error', {}).get('code') != 'INVALID_INPUT':
            raise ValueError(f'Expected 422 INVALID_INPUT for negative torque, got HTTP {invalid.status_code}.')
        print('EXPECTED_INVALID_422', json.dumps(invalid.json()))
        print('HTTP demo passed. Requests represent independent examples.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8000')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--csv', type=Path, default=DEFAULT_CSV)
    source.add_argument('--fixture', action='store_true',
                        help='Use a hand-written contract example instead of reading the CSV.')
    parser.add_argument('--limit', type=int, default=4)
    parser.add_argument('--delay', type=float, default=0)
    args = parser.parse_args()
    if args.limit < 1 or not 0 <= args.delay < float('inf'):
        parser.error('limit must be positive and delay finite/nonnegative')

    try:
        requests = demo_requests(None if args.fixture else args.csv, args.limit)
        run_demo(args.url, requests, args.delay)
    except FileNotFoundError as exc:
        parser.exit(1, f'{exc}\nUse --fixture for a contract example with a running model.\n')
    except (httpx.HTTPError, ValueError) as exc:
        parser.exit(1, f'Demo failed: {exc}\n')


if __name__ == '__main__':
    main()
