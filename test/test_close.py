"""Tests for closing a Smappee instance."""
from unittest.mock import MagicMock, patch

import pytest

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


@pytest.mark.parametrize("failing", ["load_mqtt_connection", "update_trends_and_appliance_states"])
def test_failed_load_closes_connections(failing):
    """A service location that fails to load leaves no MQTT connections behind."""
    central = MagicMock()
    local = MagicMock()
    # A Genius (50-series) uses a central and a local connection.
    connections = [central, TimeoutError] if failing == "load_mqtt_connection" else [central, local]
    api = MagicMock()
    api.get_service_locations.return_value = {
        "serviceLocations": [{"serviceLocationId": 1, "deviceSerialNumber": "5010000001"}]
    }
    api.get_metering_configuration.return_value = {
        "appliances": [], "actuators": [], "sensors": [], "measurements": [], "channels": []
    }
    smappee = Smappee(api=api)
    with patch.object(SmappeeServiceLocation, "load_mqtt_connection", side_effect=connections), \
            patch.object(
                SmappeeServiceLocation, "update_trends_and_appliance_states", side_effect=TimeoutError
            ), pytest.raises(TimeoutError):
        smappee.load_service_locations()

    central.stop.assert_called_once_with()
    if failing != "load_mqtt_connection":
        local.stop.assert_called_once_with()
    assert not smappee.service_locations


def test_stop_while_connecting_starts_no_renew_thread():
    """A connection stopped during _on_connect does not start its renew thread."""
    service_location = MagicMock()
    service_location.device_serial_number = "5010000001"
    service_location.service_location_id = 1
    connection = SmappeeMqtt(service_location=service_location, kind="central", farm=1)
    connection._client = MagicMock()
    with patch("pysmappee.mqtt.time.sleep", side_effect=lambda _: connection.stop()):
        connection._on_connect(None, None, None, 0)
    assert connection._renew_thread is None
