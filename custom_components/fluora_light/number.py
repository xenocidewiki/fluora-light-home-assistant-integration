"""Number entities for Fluora / PixelAir."""

from __future__ import annotations

from dataclasses import replace

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import FluoraConfigEntry, Pa3Coordinator
from .const import CONF_PROTOCOL, DOMAIN, PROTOCOL_PA3
from .fluora_protocol.pa3.client import Pa3ProtocolError
from .fluora_protocol.pa3.models import Parameter

COLOR_VARIETY = "color"


async def async_setup_entry(
    hass, entry: FluoraConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    if entry.data[CONF_PROTOCOL] == PROTOCOL_PA3:
        async_add_entities([Pa3ColorVariety(entry.runtime_data.coordinator, entry)])


class Pa3ColorVariety(CoordinatorEntity[Pa3Coordinator], NumberEntity):
    """How far the loaded animation spreads from its base color.

    Only some animations have this setting, so the entity is unavailable while
    any other animation is loaded.
    """

    _attr_has_entity_name = True
    _attr_name = "Color variety"
    _attr_icon = "mdi:palette"
    _attr_mode = NumberMode.SLIDER
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE

    def __init__(self, coordinator: Pa3Coordinator, entry: FluoraConfigEntry) -> None:
        super().__init__(coordinator)
        self._client = entry.runtime_data.client
        self._attr_unique_id = f"{entry.data['serial']}_color_variety"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data["serial"])}
        )

    @property
    def _parameter(self) -> Parameter | None:
        state = self.coordinator.data
        return state.animation_parameters.get(COLOR_VARIETY) if state else None

    @property
    def available(self) -> bool:
        return super().available and self._parameter is not None

    @property
    def native_value(self) -> int | None:
        parameter = self._parameter
        return round(float(parameter.value) * 100) if parameter else None

    async def async_set_native_value(self, value: float) -> None:
        # Parameter IDs belong to one animation. Read a fresh snapshot so a look
        # changed in the Fluora app cannot receive the previous look's ID.
        try:
            state = await self._client.get_state()
            await self._client.set_animation_parameter(
                COLOR_VARIETY, value / 100, allow_write=True, state=state
            )
        except (OSError, Pa3ProtocolError, TimeoutError, ValueError) as error:
            raise HomeAssistantError(f"Could not set color variety: {error}") from error
        parameters = dict(state.animation_parameters)
        parameters[COLOR_VARIETY] = replace(
            parameters[COLOR_VARIETY], value=value / 100
        )
        self.coordinator.async_set_updated_data(
            replace(state, animation_parameters=parameters)
        )
