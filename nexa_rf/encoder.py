"""Nexa self-learning 433 MHz encoder."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .const import NEXA_FREQUENCY

if TYPE_CHECKING:
    from rf_protocols import OOKCommand

ADDRESS_BITS = 26
CHANNEL_BITS = 2
UNIT_BITS = 2

REPEAT_COUNT = 20

SOF = (265, -2580)
EOF = (265,)
INTERVAL = -10665
BIT_0 = (265, -295, 265, -1280)
BIT_1 = (265, -1280, 265, -295)


@dataclass(frozen=True)
class NexaAddress:
    """Address tuple for a Nexa self-learning receiver."""

    sender_id: str
    channel: str
    unit: str

    def __post_init__(self) -> None:
        """Validate the address components."""
        _validate_bit_string(self.sender_id, ADDRESS_BITS, "sender_id")
        _validate_bit_string(self.channel, CHANNEL_BITS, "channel")
        _validate_bit_string(self.unit, UNIT_BITS, "unit")


def generate_sender_id() -> str:
    """Generate a random 26-bit sender ID."""
    value = secrets.randbits(ADDRESS_BITS)
    return f"{value:0{ADDRESS_BITS}b}"


def build_payload(address: NexaAddress, *, state: bool, group: bool = False) -> str:
    """Build the 32-bit Nexa self-learning payload."""
    return (
        address.sender_id
        + ("1" if group else "0")
        + ("1" if state else "0")
        + address.channel
        + address.unit
    )


def build_timings(address: NexaAddress, *, state: bool, group: bool = False) -> list[int]:
    """Build signed raw OOK timings for one Nexa frame."""
    payload = build_payload(address, state=state, group=group)
    timings = [*SOF]

    for bit in payload:
        timings.extend(BIT_1 if bit == "1" else BIT_0)

    timings.extend(EOF)
    timings.append(INTERVAL)
    return timings


def build_command(address: NexaAddress, *, state: bool, group: bool = False) -> OOKCommand:
    """Build an rf-protocols OOK command for Home Assistant RF transmitters."""
    from rf_protocols import OOKCommand

    return OOKCommand(
        frequency=NEXA_FREQUENCY,
        timings=build_timings(address, state=state, group=group),
        repeat_count=REPEAT_COUNT,
    )


def _validate_bit_string(value: str, length: int, field: str) -> None:
    if len(value) != length or any(bit not in "01" for bit in value):
        raise ValueError(f"{field} must be a {length}-bit string")
