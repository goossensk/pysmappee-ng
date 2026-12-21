"""Tests for the Smappee MQTT wrapper."""
import threading
import time
from unittest.mock import MagicMock, patch

import pytest

from pysmappee import mqtt
from pysmappee.mqtt import HEARTBEAT_INTERVAL, TRACKING_INTERVAL, SmappeeMqtt


@pytest.fixture(autouse=True)
def no_sleep():
    """Don't wait between turning tracking off and on."""
    with patch("pysmappee.mqtt.time.sleep"):
        yield


def _connection(kind="central"):
    service_location = MagicMock()
    service_location.service_location_uuid = "uuid"
    service_location.device_serial_number = "5010000001"
    service_location.service_location_id = 1
    connection = SmappeeMqtt(service_location=service_location, kind=kind, farm=1)
    connection._client = MagicMock()
    return connection


def _published_topics(connection):
    return [call.kwargs["topic"] for call in connection._client.publish.call_args_list]


def test_renew_only_when_stale():
    """Tracking and heartbeat are only published once their interval has passed."""
    connection = _connection()
    now = time.time()
    connection._last_tracking = now
    connection._last_heartbeat = now
    connection._renew_tracking_and_heartbeat()
    assert _published_topics(connection) == []

    connection._last_heartbeat = now - HEARTBEAT_INTERVAL - 1
    connection._renew_tracking_and_heartbeat()
    assert _published_topics(connection) == ["servicelocation/uuid/homeassistant/heartbeat"]

    connection._client.publish.reset_mock()
    connection._last_tracking = now - TRACKING_INTERVAL - 1
    connection._renew_tracking_and_heartbeat()
    assert _published_topics(connection) == ["servicelocation/uuid/tracking"] * 2


def test_connect_renews_and_keeps_renewing(monkeypatch):
    """After connecting, tracking keeps being renewed without incoming messages."""
    monkeypatch.setattr(mqtt, "RENEW_CHECK_INTERVAL", 0.01)
    connection = _connection()
    connection._on_connect(None, None, None, 0)
    try:
        connection._client.subscribe.assert_called_once_with(topic="servicelocation/uuid/#")
        assert "servicelocation/uuid/tracking" in _published_topics(connection)
        assert connection._renew_thread.daemon

        # Let the tracking go stale: the renew thread must publish it again by itself.
        connection._client.publish.reset_mock()
        renewed = threading.Event()
        connection._client.publish.side_effect = lambda **kwargs: renewed.set()
        connection._last_tracking = 0
        assert renewed.wait(2)
    finally:
        connection.stop()

    connection._renew_thread.join(2)
    assert not connection._renew_thread.is_alive()


def test_reconnect_starts_one_renew_thread(monkeypatch):
    """A reconnect reuses the running renew thread and renews right away."""
    monkeypatch.setattr(mqtt, "RENEW_CHECK_INTERVAL", 60)
    connection = _connection()
    connection._on_connect(None, None, None, 0)
    thread = connection._renew_thread
    try:
        connection._client.publish.reset_mock()
        connection._on_connect(None, None, None, 0)
        assert connection._renew_thread is thread
        assert "servicelocation/uuid/tracking" in _published_topics(connection)
    finally:
        connection.stop()


def test_local_connection_does_not_renew():
    """The local connection has no tracking to renew."""
    connection = _connection(kind="local")
    connection._on_connect(None, None, None, 0)
    connection._client.subscribe.assert_called_once_with(topic="#")
    assert connection._renew_thread is None
    connection._client.publish.assert_not_called()
