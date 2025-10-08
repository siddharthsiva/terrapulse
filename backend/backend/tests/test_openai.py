import os
import sys
import pytest
from unittest.mock import patch, MagicMock

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
import backend as _app_module
from backend.app import call_openai_simulator


def test_openai_mock_mode(monkeypatch):
    # When OPENAI_MOCK=1, call_openai_simulator should return canned response
    monkeypatch.setenv('OPENAI_MOCK', '1')
    res = call_openai_simulator('policy', 'region')
    assert isinstance(res, dict)


def test_openai_parsing_json(monkeypatch):
    # Simulate a well-formed JSON response
    monkeypatch.setenv('OPENAI_MOCK', '0')
    fake = MagicMock()
    fake.return_value = {'choices': [{'message': {'content': '{"co2_reduction_tons_per_year": 5}'}}]}
    with patch('openai.ChatCompletion.create', fake):
        res = call_openai_simulator('p', 'r')
        assert res.get('co2_reduction_tons_per_year') == 5


def test_openai_retry_and_fallback(monkeypatch):
    # Simulate a failing call then a success with non-json text
    monkeypatch.setenv('OPENAI_MOCK', '0')
    seq = [Exception('fail'), MagicMock(return_value={'choices': [{'message': {'content': 'not json'}}]})]
    def side_effect(*a, **k):
        v = seq.pop(0)
        if isinstance(v, Exception):
            raise v
        return v()

    with patch('openai.ChatCompletion.create', side_effect=side_effect):
        res = call_openai_simulator('p', 'r')
        assert 'note' in res
