"""Tests for the Smappee cloud API wrapper."""
from unittest.mock import MagicMock, patch

import pytest

from pysmappee.api import DEFAULT_TIMEOUT, SmappeeApi

CALLS = [
    ("get_service_locations", ()),
    ("get_metering_configuration", (1,)),
    ("get_service_location_info", (1,)),
    ("get_consumption", (1, 0, 1, 1)),
    ("get_sensor_consumption", (1, 1, 0, 1, 1)),
    ("get_switch_consumption", (1, 1, 0, 1, 1)),
    ("get_events", (1, 1, 0, 1)),
    ("get_actuator_state", (1, 1)),
    ("set_actuator_state", (1, 1, 1)),
    ("get_actuator_connection_state", (1, 1)),
]


@pytest.mark.parametrize(("method", "args"), CALLS)
@pytest.mark.parametrize("timeout", [None, 5])
def test_requests_use_timeout(method, args, timeout):
    """Every cloud request is sent with the configured timeout."""
    kwargs = {} if timeout is None else {"timeout": timeout}
    api = SmappeeApi("id", "secret", token={"access_token": "token"}, **kwargs)
    response = MagicMock()
    with patch("pysmappee.api.requests.get", return_value=response) as get, \
            patch("pysmappee.api.requests.post", return_value=response) as post:
        getattr(api, method)(*args)

    request = get if get.called else post
    request.assert_called_once()
    assert request.call_args.kwargs["timeout"] == (timeout or DEFAULT_TIMEOUT)


def test_refresh_tokens_uses_timeout():
    """A token refresh is sent with the configured timeout."""
    updater = MagicMock()
    api = SmappeeApi("id", "secret", token={"access_token": "token"}, token_updater=updater, timeout=7)
    api.token_updater = updater
    with patch.object(api._oauth, "refresh_token", return_value={"access_token": "new"}) as refresh:
        assert api.refresh_tokens() == {"access_token": "new"}

    assert refresh.call_args.kwargs["timeout"] == 7
    assert api.timeout == 7
