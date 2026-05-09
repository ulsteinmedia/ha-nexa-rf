"""Button platform for Nexa RF."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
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
    """Set up Nexa RF button from a config entry."""
    async_add_entities([NexaRfLearnButton(entry)])


class NexaRfLearnButton(NexaRfEntityMixin, ButtonEntity):
    """Button that sends the Nexa learning command."""

    _attr_name = "Learn"

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the learn button."""
        super().__init__(entry)
        self._attr_unique_id = f"{self._base_unique_id}_learn"

    async def async_press(self) -> None:
        """Send the ON command used by Nexa self-learning receivers."""
        await self._async_send_command(build_command(self._address, state=True))
