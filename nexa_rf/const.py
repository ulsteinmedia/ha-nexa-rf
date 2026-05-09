"""Constants for the Nexa RF integration."""

from __future__ import annotations

DOMAIN = "nexa_rf"

CONF_TRANSMITTER = "transmitter"
CONF_TRANSMITTER_DELAY = "transmitter_delay"
CONF_SENDER_ID = "sender_id"
CONF_CHANNEL = "channel"
CONF_UNIT = "unit"

DEFAULT_NAME = "Nexa RF Switch"
DEFAULT_CHANNEL = "00"
DEFAULT_UNIT = "00"
DEFAULT_TRANSMITTER_DELAY = 2.0

MIN_TRANSMITTER_DELAY = 0.0
MAX_TRANSMITTER_DELAY = 5.0

NEXA_FREQUENCY = 433_920_000
NEXA_PROTOCOL = "nexa_self_learning"
