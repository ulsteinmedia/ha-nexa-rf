"""Nexa RF integration."""

from __future__ import annotations

from typing import Any


async def async_setup_entry(hass: Any, entry: Any) -> bool:
    """Set up Nexa RF from a config entry."""
    from homeassistant.const import Platform

    platforms = (Platform.SWITCH, Platform.BUTTON)
    await hass.config_entries.async_forward_entry_setups(entry, platforms)
    return True


async def async_unload_entry(hass: Any, entry: Any) -> bool:
    """Unload a Nexa RF config entry."""
    from homeassistant.const import Platform

    platforms = (Platform.SWITCH, Platform.BUTTON)
    return await hass.config_entries.async_unload_platforms(entry, platforms)
