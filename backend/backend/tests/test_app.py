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


def test_health(client):
    rv = client.get('/health')
    assert rv.status_code == 200
    assert rv.get_json()['status'] == 'ok'


def test_ingest_and_get_region(client):
    rv = client.post('/ingest', json={'region': 'test-region', 'payload': {'temp': 42}})
    assert rv.status_code == 200
    rv2 = client.get('/regions/test-region')
    assert rv2.status_code == 200
    data = rv2.get_json()
    assert data['region'] == 'test-region'
