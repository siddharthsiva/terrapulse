import os
import sys
import pytest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import backend as _app_module
_app = _app_module.app


@pytest.fixture
def client():
    _app.config['TESTING'] = True
    with _app.test_client() as c:
        yield c


def test_simulate_policy_fallback(client):
    rv = client.post('/simulate-policy', json={'policy': 'ban coal', 'region': 'test-region'})
    assert rv.status_code == 200
    data = rv.get_json()
    assert 'impact_estimate' in data


def test_alerts_flow(client):
    # post an alert
    rv = client.post('/alerts', json={'message': 'test alert'})
    assert rv.status_code == 200
    rv2 = client.get('/alerts')
    assert rv2.status_code == 200
    data = rv2.get_json()
    assert 'test alert' in ' '.join(data.get('alerts', []))
