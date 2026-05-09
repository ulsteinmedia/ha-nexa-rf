"""Config flow for Nexa RF."""

from __future__ import annotations

import logging
import math
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er, selector

from .const import (
    CONF_CHANNEL,
    CONF_SENDER_ID,
    CONF_TRANSMITTER,
    CONF_TRANSMITTER_DELAY,
    CONF_UNIT,
    DEFAULT_CHANNEL,
    DEFAULT_NAME,
    DEFAULT_TRANSMITTER_DELAY,
    DEFAULT_UNIT,
    DOMAIN,
    MAX_TRANSMITTER_DELAY,
    MIN_TRANSMITTER_DELAY,
    NEXA_FREQUENCY,
)
from .encoder import NexaAddress, generate_sender_id

_LOGGER = logging.getLogger(__name__)


class NexaRfConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Nexa RF."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        try:
            transmitters = _get_compatible_transmitters(self.hass)
        except (HomeAssistantError, ImportError):
            return self.async_abort(reason="no_transmitters")

        if not transmitters:
            return self.async_abort(reason="no_compatible_transmitters")

        if user_input is not None:
            try:
                address = NexaAddress(
                    sender_id=user_input[CONF_SENDER_ID],
                    channel=user_input[CONF_CHANNEL],
                    unit=user_input[CONF_UNIT],
                )
            except ValueError:
                errors["base"] = "invalid_address"
            else:
                delay = _coerce_delay(user_input[CONF_TRANSMITTER_DELAY])
                if delay is None:
                    errors["base"] = "invalid_delay"
                else:
                    transmitter_ids = _resolve_transmitter_ids(
                        self.hass, user_input[CONF_TRANSMITTER]
                    )
                    if transmitter_ids is None:
                        errors["base"] = "invalid_transmitters"
                    else:
                        await self.async_set_unique_id(
                            f"{address.sender_id}_{address.channel}_{address.unit}"
                        )
                        self._abort_if_unique_id_configured()
                        return self.async_create_entry(
                            title=user_input[CONF_NAME],
                            data={
                                CONF_NAME: user_input[CONF_NAME],
                                CONF_TRANSMITTER: transmitter_ids,
                                CONF_TRANSMITTER_DELAY: delay,
                                CONF_SENDER_ID: address.sender_id,
                                CONF_CHANNEL: address.channel,
                                CONF_UNIT: address.unit,
                            },
                        )

        return self.async_show_form(
            step_id="user",
            data_schema=self._user_schema(transmitters),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> NexaRfOptionsFlow:
        """Create the options flow."""
        return NexaRfOptionsFlow()

    @staticmethod
    def _user_schema(transmitters: list[str]) -> vol.Schema:
        """Return the user step schema."""
        return vol.Schema(
            {
                vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Required(CONF_TRANSMITTER): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        include_entities=transmitters,
                        multiple=True,
                    ),
                ),
                vol.Required(
                    CONF_TRANSMITTER_DELAY,
                    default=DEFAULT_TRANSMITTER_DELAY,
                ): _transmitter_delay_selector(),
                vol.Required(CONF_SENDER_ID, default=generate_sender_id()): (
                    str
                ),
                vol.Required(CONF_CHANNEL, default=DEFAULT_CHANNEL): str,
                vol.Required(CONF_UNIT, default=DEFAULT_UNIT): str,
            }
        )


class NexaRfOptionsFlow(config_entries.OptionsFlow):
    """Handle Nexa RF options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Manage Nexa RF options."""
        errors: dict[str, str] = {}
        data = _editable_entry_data(self.config_entry)

        try:
            transmitters = _get_compatible_transmitters(self.hass)
        except (HomeAssistantError, ImportError):
            transmitters = []

        if user_input is not None:
            delay = _coerce_delay(user_input[CONF_TRANSMITTER_DELAY])
            if delay is None:
                errors["base"] = "invalid_delay"
            else:
                transmitter_ids = _resolve_transmitter_ids(
                    self.hass, user_input[CONF_TRANSMITTER]
                )
                if transmitter_ids is None:
                    errors["base"] = "invalid_transmitters"
                else:
                    return self.async_create_entry(
                        title="",
                        data={
                            CONF_TRANSMITTER: transmitter_ids,
                            CONF_TRANSMITTER_DELAY: delay,
                        },
                    )

        return self.async_show_form(
            step_id="init",
            data_schema=self._options_schema(data, transmitters),
            errors=errors,
        )

    def _options_schema(
        self, data: dict[str, Any], transmitters: list[str]
    ) -> vol.Schema:
        """Return the options schema."""
        registry = er.async_get(self.hass)
        transmitter_entity_ids = [
            transmitter_entry.entity_id
            for transmitter in _as_list(data[CONF_TRANSMITTER])
            if (transmitter_entry := registry.async_get(transmitter)) is not None
        ]
        return vol.Schema(
            {
                vol.Required(
                    CONF_TRANSMITTER,
                    default=transmitter_entity_ids,
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        include_entities=transmitters or transmitter_entity_ids,
                        multiple=True,
                    ),
                ),
                vol.Required(
                    CONF_TRANSMITTER_DELAY,
                    default=_default_transmitter_delay(data),
                ): _transmitter_delay_selector(),
            }
        )


def _get_compatible_transmitters(hass: Any) -> list[str]:
    """Return RF transmitters compatible with Nexa self-learning commands."""
    from homeassistant.components.radio_frequency import (
        ModulationType,
        async_get_transmitters,
    )

    try:
        return async_get_transmitters(
            hass,
            frequency=NEXA_FREQUENCY,
            modulation=ModulationType.OOK,
        )
    except HomeAssistantError:
        raise
    except Exception as err:
        _LOGGER.exception("Unexpected error while looking up RF transmitters")
        raise HomeAssistantError("Unexpected RF transmitter lookup error") from err


def _editable_entry_data(config_entry: config_entries.ConfigEntry) -> dict[str, Any]:
    """Return config entry data with editable options applied."""
    data = dict(config_entry.data)
    for option in (CONF_TRANSMITTER, CONF_TRANSMITTER_DELAY):
        if option in config_entry.options:
            data[option] = config_entry.options[option]
    return data


def _transmitter_delay_selector() -> selector.NumberSelector:
    """Return the transmitter delay selector."""
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=MIN_TRANSMITTER_DELAY,
            max=MAX_TRANSMITTER_DELAY,
            step=0.5,
            mode=selector.NumberSelectorMode.BOX,
            unit_of_measurement="s",
        )
    )


def _default_transmitter_delay(data: dict[str, Any]) -> float:
    """Return a valid transmitter delay default."""
    delay = _coerce_delay(data.get(CONF_TRANSMITTER_DELAY))
    if delay is None:
        return DEFAULT_TRANSMITTER_DELAY
    return delay


def _coerce_delay(value: Any) -> float | None:
    """Coerce and validate a transmitter delay value."""
    try:
        delay = float(value)
    except (TypeError, ValueError):
        return None

    if not math.isfinite(delay):
        return None
    if delay < MIN_TRANSMITTER_DELAY or delay > MAX_TRANSMITTER_DELAY:
        return None
    return delay


def _resolve_transmitter_ids(hass: Any, selection: Any) -> list[str] | None:
    """Resolve selected RF transmitter entity IDs to registry IDs."""
    registry = er.async_get(hass)
    transmitter_ids: list[str] = []

    for transmitter in _as_list(selection):
        entity_entry = registry.async_get(transmitter)
        if entity_entry is None:
            return None
        transmitter_ids.append(entity_entry.id)

    return transmitter_ids or None


def _as_list(value: Any) -> list[str]:
    """Return a transmitter value as a list."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return value
    return []
