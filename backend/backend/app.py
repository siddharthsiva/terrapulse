from flask import Flask, request, jsonify, Response
from flask_cors import CORS

import os
import redis
import openai
import time
import json
from sqlalchemy import text

from . import db as db_module

app = Flask(__name__)
CORS(app)


# In-memory cache fallback used when Redis is unreachable (useful for tests/local)
class InMemoryCache:
    def __init__(self):
        self._data = {}

    def rpush(self, name, *values):
        lst = self._data.setdefault(name, [])
        for v in values:
            lst.append(v)
        return len(lst)

    def lrange(self, name, start, end):
        lst = self._data.get(name, [])
        # Normalize negative indices similar to redis
        if start < 0:
            start = max(0, len(lst) + start)
        if end < 0:
            end = max(-1, len(lst) + end)
        # redis lrange is inclusive of end
        end_inclusive = end + 1
        return lst[start:end_inclusive]


# Simple redis client (uses REDIS_URL env or localhost). Try connecting, else use in-memory cache.
redis_url = os.getenv('REDIS_URL', 'redis://redis:6379/0')
try:
    cache = redis.from_url(redis_url)
    # perform a quick ping to ensure host resolution/connectivity; if it fails, fallback
    try:
        cache.ping()
    except Exception:
        cache = InMemoryCache()
except Exception:
    cache = InMemoryCache()

# Initialize DB module (will create engine/session helpers)
db = db_module

# OpenAI configuration (optional). If OPENAI_API_KEY set, simulator will call OpenAI.
openai_api_key = os.getenv('OPENAI_API_KEY')
openai_model = os.getenv('OPENAI_MODEL', 'gpt-3.5-turbo')
openai_mock = os.getenv('OPENAI_MOCK', '0') == '1'
openai_timeout = float(os.getenv('OPENAI_TIMEOUT', '10'))
openai_retries = int(os.getenv('OPENAI_RETRIES', '2'))
if openai_api_key:
    openai.api_key = openai_api_key


def call_openai_simulator(policy: str, region: str) -> dict:
    """Call OpenAI to get a policy impact estimate. Returns a dict with estimated impacts.

    Falls back to a simple deterministic estimate on failure.
    """
    # read mock/api key at call time to respect runtime env changes (tests may monkeypatch env)
    local_openai_mock = os.getenv('OPENAI_MOCK', '0') == '1'
    local_openai_api_key = os.getenv('OPENAI_API_KEY')
    local_openai_model = os.getenv('OPENAI_MODEL', openai_model)
    if local_openai_mock:
        # return a conservative canned response for local/dev
        return {'co2_reduction_tons_per_year': 12.5, 'economic_impact_percent': -0.3, 'confidence': 'medium'}
    prompt = (
        f"You are an environmental policy analyst. Given the policy: '{policy}' and the region: '{region}', "
        "provide a short JSON object with keys: co2_reduction_tons_per_year (number), "
        "economic_impact_percent (number), and confidence (low/medium/high). Keep it concise."
    )
    # retry with exponential backoff
    import json
    import re
    backoff = 0.5
    for attempt in range(openai_retries + 1):
        try:
            resp = openai.ChatCompletion.create(
                model=openai_model,
                messages=[{'role': 'user', 'content': prompt}],
                max_tokens=150,
                temperature=0.2,
                request_timeout=openai_timeout,
            )
            text = resp['choices'][0]['message']['content']
            # Try to parse JSON out of the response conservatively
            try:
                parsed = json.loads(text)
                return parsed
            except Exception:
                # try to find a JSON block inside text
                m = re.search(r"\{.+\}", text, re.DOTALL)
                if m:
                    try:
                        return json.loads(m.group(0))
                    except Exception:
                        return {'note': text}
                return {'note': text}
        except Exception:
            if attempt < openai_retries:
                time.sleep(backoff)
                backoff *= 2
                continue
            return None



@app.route('/stream/alerts')
def stream_alerts():
    """Server-Sent Events endpoint that streams alerts in real-time.

    If Redis is available it subscribes to the 'alerts' channel; otherwise polls the in-memory cache.
    """
    def event_stream():
        # First send a backlog of recent alerts (so clients receive recent events immediately)
        try:
            items = cache.lrange('alerts', -50, -1)
            for i in items:
                data = i.decode('utf-8') if isinstance(i, bytes) else str(i)
                yield f"data: {data}\n\n"
        except Exception:
            pass

        # If redis-backed cache provides pubsub, subscribe to live events
        try:
            if hasattr(cache, 'pubsub'):
                pub = cache.pubsub()
                pub.subscribe('alerts')
                for message in pub.listen():
                    if message is None:
                        continue
                    if message.get('type') == 'message':
                        data = message.get('data')
                        if isinstance(data, bytes):
                            data = data.decode('utf-8')
                        yield f"data: {data}\n\n"
                return
        except Exception:
            # fall through to polling fallback
            pass

        # polling fallback for InMemoryCache
        last_len = 0
        while True:
            try:
                items = cache.lrange('alerts', -50, -1)
                # normalize bytes->str
                normalized = []
                for i in items:
                    if isinstance(i, bytes):
                        normalized.append(i.decode('utf-8'))
                    else:
                        normalized.append(str(i))
                if len(normalized) > last_len:
                    for i in normalized[last_len:]:
                        yield f"data: {i}\n\n"
                    last_len = len(normalized)
            except Exception:
                pass
            time.sleep(1)

    return Response(event_stream(), mimetype='text/event-stream')


@app.route('/health')
def health():
    return jsonify({'status': 'ok'})


@app.route('/ingest', methods=['POST'])
def ingest():
    """Ingest sensor or satellite data. Expects JSON with 'region' and 'payload'."""
    data = request.get_json() or {}
    region = data.get('region')
    payload = data.get('payload')
    if not region or payload is None:
        return jsonify({'error': 'region and payload required'}), 400

    # Persist to DB if available, else fallback to redis list
    created = None
    if os.getenv('DATABASE_URL'):
        try:
            session = db.get_session()
            region_obj = db.Region(name=region, data=str(payload))
            session.add(region_obj)
            session.commit()
            created = {'id': region_obj.id}
        except Exception:
            # DB failed — fallback to redis
            key = f"region:{region}:ingest"
            cache.rpush(key, str(payload))
    else:
        key = f"region:{region}:ingest"
        cache.rpush(key, str(payload))
    return jsonify({'status': 'ingested', 'region': region})


@app.route('/regions/<region>', methods=['GET'])
def get_region(region):
    # Return last 10 ingested items for region
    # If DB configured, return last 10 rows for region
    if os.getenv('DATABASE_URL'):
        try:
            session = db.get_session()
            rows = session.query(db.Region).filter(db.Region.name == region).order_by(db.Region.id.desc()).limit(10).all()
            items = [{'id': r.id, 'data': r.data} for r in rows]
            return jsonify({'region': region, 'recent': items})
        except Exception:
            pass

    key = f"region:{region}:ingest"
    items = cache.lrange(key, -10, -1)
    normalized = []
    for i in items:
        if isinstance(i, bytes):
            normalized.append(i.decode('utf-8'))
        else:
            normalized.append(str(i))
    items = normalized
    return jsonify({'region': region, 'recent': items})


@app.route('/regions/<region>/geojson', methods=['GET'])
def get_region_geojson(region):
    """Return GeoJSON for a named region (reads from PostGIS if available, else returns a demo polygon)."""
    # Try DB-backed region geometry via ST_AsGeoJSON
    if os.getenv('DATABASE_URL'):
        try:
            session = db.get_session()
            row = session.execute(text("SELECT ST_AsGeoJSON(geom) AS geojson FROM regions WHERE name = :name"), {'name': region}).fetchone()
            if row and row['geojson']:
                try:
                    geometry = json.loads(row['geojson'])
                    feature = {'type': 'Feature', 'properties': {'name': region}, 'geometry': geometry}
                    return jsonify({'type': 'FeatureCollection', 'features': [feature]})
                except Exception:
                    # fall through to fallback
                    pass
        except Exception:
            pass

    # Fallback demo polygon so frontend always has something to render
    sample = {
        'type': 'FeatureCollection',
        'features': [
            {
                'type': 'Feature',
                'properties': {'name': region},
                'geometry': {
                    'type': 'Polygon',
                    'coordinates': [[[-5.0, 50.0], [0.0, 50.0], [0.0, 55.0], [-5.0, 55.0], [-5.0, 50.0]]]
                }
            }
        ]
    }
    return jsonify(sample)


@app.route('/simulate-policy', methods=['POST'])
def simulate_policy():
    data = request.get_json() or {}
    policy = data.get('policy')
    region = data.get('region')
    if not policy or not region:
        return jsonify({'error': 'policy and region required'}), 400
    # If OpenAI is configured, try to call it
    ai_result = None
    if openai_api_key:
        ai_result = call_openai_simulator(policy, region)

    if ai_result:
        result = {
            'region': region,
            'policy': policy,
            'impact_estimate': ai_result,
            'note': 'Result from OpenAI'
        }
    else:
        # deterministic fallback
        result = {
            'region': region,
            'policy': policy,
            'impact_estimate': {
                'co2_reduction_tons_per_year': len(policy) * 0.1,
                'economic_impact_percent': -0.5,
            },
            'note': 'Deterministic fallback estimate (OpenAI not configured or failed)'
        }

    # Publish an alert if impact estimate suggests notable CO2 reduction
    try:
        impact = result.get('impact_estimate')
        co2 = None
        if isinstance(impact, dict):
            co2 = impact.get('co2_reduction_tons_per_year')
            if co2 and float(co2) > 10:
                alert = {'region': region, 'policy': policy, 'message': f'Estimated CO2 reduction: {co2} t/yr'}
                # store in alerts list
                try:
                    cache.rpush('alerts', str(alert))
                    # publish to channel if supported
                    if hasattr(cache, 'publish'):
                        try:
                            cache.publish('alerts', str(alert))
                        except Exception:
                            pass
                except Exception:
                    pass
    except Exception:
        pass

    return jsonify(result)




@app.route('/alerts', methods=['POST'])
def post_alert():
    data = request.get_json() or {}
    msg = data.get('message')
    if not msg:
        return jsonify({'error': 'message required'}), 400
    alert = {'message': msg}
    try:
        cache.rpush('alerts', str(alert))
        if hasattr(cache, 'publish'):
            try:
                cache.publish('alerts', str(alert))
            except Exception:
                pass
    except Exception:
        pass
    return jsonify({'status': 'alert posted'})


@app.route('/alerts', methods=['GET'])
def get_alerts():
    items = cache.lrange('alerts', -50, -1)
    normalized = []
    for i in items:
        if isinstance(i, bytes):
            normalized.append(i.decode('utf-8'))
        else:
            normalized.append(str(i))
    return jsonify({'alerts': normalized})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
