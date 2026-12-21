"""Tests for closing a Smappee instance."""
from unittest.mock import MagicMock, patch

from pysmappee import Smappee
from pysmappee.mqtt import SmappeeLocalMqtt, SmappeeMqtt
from pysmappee.servicelocation import SmappeeServiceLocation


def _service_location():
    with patch.object(SmappeeServiceLocation, "load_configuration"):
        service_location = SmappeeServiceLocation(
            device_serial_number="5010000001", smappee_api=MagicMock(), service_location_id=1
        )
    service_location.mqtt_connection_central = MagicMock()
    service_location.mqtt_connection_local = MagicMock()
    return service_location


def test_close_stops_all_connections():
    """Closing a Smappee instance stops every MQTT connection once."""
    api = MagicMock(spec=["get_service_locations"])
    smappee = Smappee(api=api)
    service_location = _service_location()
    central = service_location.mqtt_connection_central
    local = service_location.mqtt_connection_local
    smappee.service_locations[1] = service_location

    smappee.close()
    central.stop.assert_called_once_with()
    local.stop.assert_called_once_with()
    assert service_location.mqtt_connection_central is None
    assert service_location.mqtt_connection_local is None

    # Closing twice is harmless.
    smappee.close()
    central.stop.assert_called_once_with()


def test_close_stops_local_mqtt_api():
    """A Smappee Genius in local mode also stops its local MQTT api."""
    api = MagicMock(spec=SmappeeLocalMqtt)
    Smappee(api=api, serialnumber="5010000001").close()
    api.stop.assert_called_once_with()


def test_mqtt_stop_disconnects():
    """Stopping a connection disconnects it and stops the network loop."""
    service_location = MagicMock()
    connection = SmappeeMqtt(service_location=service_location, kind="central", farm=1)
    connection.stop()  # never started

    client = connection._client = MagicMock()
    connection.stop()
    client.disconnect.assert_called_once_with()
    client.loop_stop.assert_called_once_with()
    assert connection._stop_event.is_set()

    local = SmappeeLocalMqtt(serial_number="5010000001")
    local.stop()  # never started
    local._client = MagicMock()
    local.stop()
    local._client.disconnect.assert_called_once_with()
