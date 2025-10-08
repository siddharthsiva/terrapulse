import os
import sys
import pytest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import backend as _app_module
_app = _app_module.app


@pytest.fixture
def client():
    _app.config['TESTING'] = True
    # ensure DATABASE_URL not set so fallback polygon is used
    env_db = os.environ.pop('DATABASE_URL', None)
    with _app.test_client() as c:
        yield c
    if env_db is not None:
        os.environ['DATABASE_URL'] = env_db


def test_geojson_fallback(client):
    rv = client.get('/regions/test-region/geojson')
    assert rv.status_code == 200
    data = rv.get_json()
    assert data['type'] == 'FeatureCollection'
    assert 'features' in data and len(data['features']) >= 1
    geom = data['features'][0]['geometry']
    assert geom['type'] == 'Polygon'
