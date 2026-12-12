"""
test_arbitration_client.py
Tests to prove our Telephone Line works and the Emergency Backup triggers on failure.
"""
import pytest
import requests
from unittest.mock import patch, Mock
from app.arbitration_client import ArbitrationClient

def test_client_sends_payload_and_returns_decision():
    """The client should POST to the API and return the JSON decision."""
    client = ArbitrationClient()
    
    # Mock the HTTP response
    mock_response = Mock()
    mock_response.json.return_value = {"winning_action": "SCALE_UP", "winning_engine": "RL_ENGINE"}
    mock_response.raise_for_status = Mock()

    with patch('requests.post', return_value=mock_response) as mock_post:
        result = client.send_for_arbitration({}, {"action": "SCALE_UP"}, {})

    mock_post.assert_called_once()
    assert result["winning_action"] == "SCALE_UP"

def test_client_fallback_on_network_failure():
    """If the API is unreachable, the client must trigger the safe local fallback."""
    client = ArbitrationClient()
    
    # Simulate a specific Network Connection Error (not a generic Exception)
    with patch('requests.post', side_effect=requests.exceptions.ConnectionError("Connection Refused")):
        result = client.send_for_arbitration({}, {"action": "RESTART_POD"}, {})

    assert result["winning_engine"] == "RL_ENGINE_LOCAL_FALLBACK"
    assert result["mode"] == "local_fallback"
    assert result["winning_action"] == "RESTART_POD"