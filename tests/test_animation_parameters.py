"""Writes to settings that belong to the loaded animation."""

import asyncio
from copy import deepcopy

import pytest

from fluora_protocol.pa3.client import Pa3Client
from fluora_protocol.pa3.models import Pa3State

from tests.test_fake_server import SNAPSHOT, FakePa3Writes


def _state(*labels: str) -> Pa3State:
    snapshot = deepcopy(SNAPSHOT)
    snapshot["payload"]["dashboard"] = {
        "parameters": [
            {"i": f"{label}-id", "l": label, "t": "float", "v": 0.25} for label in labels
        ]
    }
    return Pa3State.from_snapshot(snapshot)


def _set(state: Pa3State, value: float, **kwargs) -> list[dict]:
    async def run() -> list[dict]:
        protocol = FakePa3Writes()
        transport, _ = await asyncio.get_running_loop().create_datagram_endpoint(
            lambda: protocol, local_addr=("127.0.0.1", 0)
        )
        try:
            port = transport.get_extra_info("sockname")[1]
            async with Pa3Client("127.0.0.1", port=port) as client:
                await client.set_animation_parameter("color", value, state=state, **kwargs)
        finally:
            transport.close()
        return protocol.writes

    return asyncio.run(run())


def test_writes_the_loaded_animations_parameter_id() -> None:
    writes = _set(_state("density", "color"), 0.9, allow_write=True)
    assert writes == [{"id": "color-id", "value": 0.9}]


def test_rejects_an_animation_without_the_setting() -> None:
    with pytest.raises(ValueError, match="no color setting"):
        _set(_state("speed", "size"), 0.9, allow_write=True)


def test_rejects_out_of_range_and_ungated_writes() -> None:
    with pytest.raises(ValueError, match="between"):
        _set(_state("color"), 1.5, allow_write=True)
    with pytest.raises(PermissionError):
        _set(_state("color"), 0.5)
