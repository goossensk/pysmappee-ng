pysmappee-ng
============

Unofficial, maintained fork of [pysmappee](https://github.com/smappee/pysmappee), the Python library for the Smappee
dev API (v3) and MQTT interface. It is used by the [Home Assistant integration](https://www.home-assistant.io/integrations/smappee).

This fork is not made or supported by Smappee. The original library has not been updated since 2021; this fork fixes
problems that make the Home Assistant sensors freeze.

Installation
------------

    $ pip3 install pysmappee-ng

The package name changed, but the module did not: you still `import pysmappee`. Don't install `pysmappee` and
`pysmappee-ng` side by side.

Changelog
---------
0.3.2
* A service location that fails to load closes the MQTT connections it already started
* Stopping a connection that is still connecting no longer leaves its renew thread running

0.3.1
* `Smappee.close()` and `SmappeeServiceLocation.close()` close all MQTT connections, so an instance can be
  dropped without leaving connections and threads behind
* `SmappeeMqtt.stop()` and `SmappeeLocalMqtt.stop()` also disconnect, and no longer fail when never started

0.3.0 (first pysmappee-ng release)
* Cloud requests and token refreshes time out after 30 seconds (configurable with `SmappeeApi(timeout=...)`),
  so a request that never gets an answer no longer blocks forever
* The central MQTT connection renews realtime tracking and the heartbeat from its own thread, so realtime
  values no longer stop for hours. The `schedule` jobs that were never run are gone, and so is the dependency
* `SmappeeMqtt.stop()` also stops that thread

0.0.1
* Initial commit

0.0.2
* Rename smappee directory

0.0.3
* Sync dev API

0.0.{4, 5, 6}
* Actuator connection state
* Platform option
* Measurement index check
* Location details source change

0.0.{7, 8, 9}
* Support comfort plug state change
* Add locations without active device
* Disable IO modules
* Align connection state values

0.1.{0, 1}
* Refactor api to work with implicit account linking
* Only keep farm variable in API class

0.1.{2, 3}
* Only use local MQTT for 20- and 50-series
* 11-series do have solar production

0.1.4
* Extend service location class with voltage and reactive bools
* Extend model mapping

0.1.5
* Catch expired token as an HTTPError

0.2.{0, .., 9}
* Implement standalone local API
* Only create objects if the serialnumber is known
* Review local API exception handling

0.2.10
* Phase 2 Local API (support Smappee Pro/Plus)
* Local API improvements (Switch current status, cache load)

0.2.11
* Activate IO modules

0.2.{12, 13}
* Move requirements to setup.py file

0.2.14
* Exclude test package

0.2.{15, 16, 17}
* Review consumption and production indices for solar series
* Fix caching for local polling

0.2.{18, ..., 25}
* Prepare local Smappee Genius support (local mqtt)
* Remove smart device support

0.2.{26, 27}
* Review tracking schedule

0.2.{28, 29}
* Review MQTT connection


Support
-------
If you find a bug, have any questions about how to use PySmappee or have suggestions for improvements then feel free to 
file an issue on [https://github.com/goossensk/pysmappee-ng/issues](https://github.com/goossensk/pysmappee-ng/issues).

License
-------
(MIT License)

