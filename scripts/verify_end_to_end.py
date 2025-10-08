#!/usr/bin/env python3
"""Simple end-to-end verifier for TerraPulse.

Usage:
  python scripts/verify_end_to_end.py

It expects the stack to be running at http://localhost:5000 and the frontend at :3000
This script will:
- GET /health
- POST /simulate-policy (mock policy)
- GET /alerts
- Open /stream/alerts and listen for ~5 seconds
"""
import time
import json
import requests


BASE = 'http://localhost:5000'


def main():
    print('Checking health...')
    try:
        r = requests.get(BASE + '/health', timeout=5)
        print('health:', r.status_code, r.text)
    except Exception as e:
        print('health check failed:', e)
        return

    print('Calling simulator...')
    try:
        r = requests.post(BASE + '/simulate-policy', json={'policy': 'ban coal', 'region': 'sample-region'}, timeout=10)
        print('simulate:', r.status_code, r.text)
    except Exception as e:
        print('simulate failed:', e)

    print('Getting alerts...')
    alerts_list = None
    try:
        r = requests.get(BASE + '/alerts', timeout=5)
        print('alerts:', r.status_code, r.text)
        alerts_list = r.json().get('alerts', [])
    except Exception as e:
        print('alerts failed:', e)

    # If there are no alerts, post a test alert so SSE will emit something during our listen window
    if not alerts_list:
        print('Posting a test alert to ensure SSE emits an event...')
        try:
            requests.post(BASE + '/alerts', json={'message': 'verify-alert-from-script'}, timeout=5)
        except Exception as e:
            print('failed to post test alert:', e)

    print('Listening to SSE /stream/alerts for ~6 seconds...')
    try:
        with requests.get(BASE + '/stream/alerts', stream=True, timeout=15) as resp:
            if resp.status_code != 200:
                print('SSE stream returned', resp.status_code)
                return
            start = time.time()
            for line in resp.iter_lines(decode_unicode=True):
                if line:
                    print('SSE:', line)
                if time.time() - start > 6:
                    break
    except requests.exceptions.ReadTimeout:
        # It's fine if the SSE stream didn't produce data within the timeout window
        print('SSE listen timed out without events (no alerts produced).')
    except Exception as e:
        print('SSE listen failed:', e)


if __name__ == '__main__':
    main()
