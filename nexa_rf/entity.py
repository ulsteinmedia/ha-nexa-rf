"""Shared Nexa RF entity helpers."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.components import radio_frequency
from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo

from .const import (
    CONF_CHANNEL,
    CONF_SENDER_ID,
    CONF_TRANSMITTER,
    CONF_TRANSMITTER_DELAY,
    CONF_UNIT,
    DEFAULT_TRANSMITTER_DELAY,
    DOMAIN,
    MIN_TRANSMITTER_DELAY,
    NEXA_PROTOCOL,
)
from .encoder import NexaAddress

_LOGGER = logging.getLogger(__name__)


class NexaRfEntityMixin:
    """Shared behavior for Nexa RF entities."""

    _attr_has_entity_name = True

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize shared entity state."""
        self._entry = entry
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Nexa",
            model="Self-learning RF 433 MHz",
        )

    @property
    def _data(self) -> dict:
        data = dict(self._entry.data)
        for option in (CONF_TRANSMITTER, CONF_TRANSMITTER_DELAY):
            if option in self._entry.options:
                data[option] = self._entry.options[option]
        return data

    @property
    def _address(self) -> NexaAddress:
        data = self._data
        return NexaAddress(
            sender_id=data[CONF_SENDER_ID],
            channel=data[CONF_CHANNEL],
            unit=data[CONF_UNIT],
        )

    @property
    def _transmitters(self) -> list[str]:
        transmitters = self._data[CONF_TRANSMITTER]
        if isinstance(transmitters, str):
            return [transmitters]
        return list(transmitters)

    @property
    def _transmitter_delay(self) -> float:
        value = self._data.get(
            CONF_TRANSMITTER_DELAY,
            DEFAULT_TRANSMITTER_DELAY,
        )
        try:
            delay = float(value)
        except (TypeError, ValueError):
            return DEFAULT_TRANSMITTER_DELAY
        return max(delay, MIN_TRANSMITTER_DELAY)

    @property
    def _base_unique_id(self) -> str:
        data = self._data
        return (
            f"{NEXA_PROTOCOL}_{data[CONF_SENDER_ID]}_"
            f"{data[CONF_CHANNEL]}_{data[CONF_UNIT]}"
        )

    async def _async_send_command(self, command: Any) -> None:
        """Send an RF command through all configured transmitters."""
        errors: list[HomeAssistantError] = []
        transmitters = self._transmitters
        if not transmitters:
            raise HomeAssistantError("No Nexa RF transmitters configured")

        for index, transmitter in enumerate(transmitters):
            try:
                await radio_frequency.async_send_command(
                    self.hass,
                    transmitter,
                    command,
                )
            except HomeAssistantError as err:
                errors.append(err)
                _LOGGER.warning(
                    "Failed to send Nexa RF command with transmitter %s: %s",
                    transmitter,
                    err,
                )

            if index < len(transmitters) - 1:
                await asyncio.sleep(self._transmitter_delay)

        if errors and len(errors) == len(transmitters):
            raise HomeAssistantError(
                "Failed to send Nexa RF command with all configured transmitters"
            ) from errors[0]
