"""Switch platform for Nexa RF."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .encoder import build_command
from .entity import NexaRfEntityMixin


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Nexa RF switch from a config entry."""
    async_add_entities([NexaRfSwitch(entry)])


class NexaRfSwitch(NexaRfEntityMixin, SwitchEntity):
    """Representation of a Nexa RF self-learning switch."""

    _attr_name = None

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the switch."""
        super().__init__(entry)
        self._attr_unique_id = self._base_unique_id
        self._attr_is_on = False

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the Nexa switch on."""
        await self._async_send_command(build_command(self._address, state=True))
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the Nexa switch off."""
        await self._async_send_command(build_command(self._address, state=False))
        self._attr_is_on = False
        self.async_write_ha_state()
