"""Independent HTTP API smoke client; dataset rows are not a chronological sensor stream."""
import argparse
import json
from pathlib import Path
import time
import httpx
from ml.eda import load_ai4i
from iot.simulator import map_row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8000')
    parser.add_argument('--csv', type=Path, default=Path('data/raw/ai4i2020.csv'))
    parser.add_argument('--limit', type=int, default=4)
    parser.add_argument('--delay', type=float, default=0)
    args = parser.parse_args()
    if args.limit < 1 or not 0 <= args.delay < float('inf'):
        parser.error('limit must be positive and delay finite/nonnegative')
    frame = load_ai4i(args.csv)
    # Deliberately spread sample positions across the file; no timestamped-history claim.
    spread = list(range(0, len(frame), max(1, len(frame) // args.limit)))
    # Labels select smoke-test examples only; they never enter a request or evaluation.
    positive = frame.index[frame['Machine failure'] == 1].tolist()[:1]
    indices = list(dict.fromkeys([0, *positive, *spread]))[:args.limit]
    with httpx.Client(base_url=args.url, timeout=5) as client:
        health = client.get('/health'); health.raise_for_status()
        print('HEALTH', json.dumps(health.json()))
        if not health.json()['model_ready']:
            raise RuntimeError('API model is unavailable. Regenerate the artifact and restart the service.')
        for index in indices:
            payload = map_row(frame.iloc[index].to_dict())
            response = client.post('/predict', json=payload); response.raise_for_status()
            print(json.dumps({'csv_position': index, 'request': payload, 'response': response.json()}))
            if args.delay:
                time.sleep(args.delay)
        invalid = dict(payload, torque_nm=-1)
        response = client.post('/predict', json=invalid)
        assert response.status_code == 422, response.text
        print('EXPECTED_INVALID_422', json.dumps(response.json()))
        print('Independent ML HTTP demo passed; rows are dataset samples, not chronological telemetry.')


if __name__ == '__main__':
    main()
