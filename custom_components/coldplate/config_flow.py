"""Set up, move or reauthenticate a Coldplate instance."""

import re
from typing import Any

import probatio as vol
from aiohttp import ClientError
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
)
from homeassistant.const import CONF_API_KEY, CONF_HOST, CONF_PORT
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .client import ColdplateError, credentials, local_address, parse_pairing, probe
from .const import DOMAIN, INFO, PAIRING
from .units import UNITS

SECRET = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
PORT = vol.All(vol.Coerce(int), vol.Range(min=1024, max=65535))


class ColdplateFlow(ConfigFlow, domain=DOMAIN):
    """Pair by string or by individual fields."""

    VERSION = 1
    _expected = None
    _endpoint = None

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry):
        return {"binding": BindingFlow}

    async def async_step_zeroconf(self, discovery_info):
        instance = discovery_info.properties.get("id")
        if (
            discovery_info.properties.get("api") != "1"
            or not isinstance(instance, str)
            or not re.fullmatch(r"[0-9a-f]{12}", instance)
            or discovery_info.ip_address.version != 4
            or not discovery_info.port
            or not 1024 <= discovery_info.port <= 65535
        ):
            return self.async_abort(reason="not_local")
        host = str(discovery_info.ip_address)
        try:
            await local_address(host)
        except ColdplateError:
            return self.async_abort(reason="not_local")
        await self.async_set_unique_id(instance)
        self._abort_if_unique_id_configured()
        self._expected = instance
        self._endpoint = {CONF_HOST: host, CONF_PORT: discovery_info.port}
        self.context["title_placeholders"] = {"host": host}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input=None):
        return await self._form(
            "confirm",
            {**self._endpoint, **user_input} if user_input else None,
            {vol.Required(CONF_API_KEY): SECRET},
        )

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="user", menu_options=["pair", "manual"])

    async def async_step_pair(self, user_input=None) -> ConfigFlowResult:
        return await self._form("pair", user_input, {vol.Required(PAIRING): SECRET})

    async def async_step_manual(self, user_input=None) -> ConfigFlowResult:
        return await self._form(
            "manual",
            user_input,
            {
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_PORT, default=3184): PORT,
                vol.Required(CONF_API_KEY): SECRET,
            },
        )

    async def async_step_reconfigure(self, user_input=None) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        return await self._form(
            "reconfigure",
            user_input,
            {
                vol.Required(CONF_HOST, default=entry.data[CONF_HOST]): str,
                vol.Required(CONF_PORT, default=entry.data[CONF_PORT]): PORT,
                vol.Optional(CONF_API_KEY): SECRET,
            },
            entry,
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None) -> ConfigFlowResult:
        return await self._form(
            "reauth_confirm",
            user_input,
            {
                vol.Required(PAIRING): SECRET,
            },
            self._get_reauth_entry(),
        )

    async def _form(self, step, user_input, schema, entry=None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            try:
                if PAIRING in user_input:
                    data = parse_pairing(user_input[PAIRING])
                else:
                    key = user_input.get(CONF_API_KEY) or (
                        entry.data[CONF_API_KEY] if entry else ""
                    )
                    data = credentials(
                        user_input[CONF_HOST], user_input[CONF_PORT], key
                    )
                data.update(await probe(async_get_clientsession(self.hass), data))
                if self._expected and data[INFO]["instance"] != self._expected:
                    return self.async_abort(reason="unique_id_mismatch")
            except ColdplateError as error:
                errors["base"] = error.code
            except ClientError, OSError, TimeoutError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(
                    data[INFO]["instance"], raise_on_progress=False
                )
                if entry:
                    self._abort_if_unique_id_mismatch()
                    return self.async_update_reload_and_abort(entry, data=data)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=data[INFO].get("name") or "Coldplate", data=data
                )
        return self.async_show_form(
            step_id=step,
            data_schema=vol.Schema(schema),
            errors=errors,
            description_placeholders={"host": self._endpoint[CONF_HOST]}
            if self._endpoint
            else None,
        )


class BindingFlow(ConfigSubentryFlow):
    """Bind a sensor to an unclaimed destination from the signed catalogue."""

    _target = None

    async def async_step_user(self, user_input=None):
        entry = self._get_entry()
        claimed = {sub.data["target"] for sub in entry.subentries.values()}
        choices = {
            key: item.get("name") or key
            for key, item in entry.data.get("controls", {}).items()
            if item.get("type") == "feed"
            and item.get("unit") in UNITS
            and key not in claimed
        }
        if not choices:
            return self.async_abort(reason="no_values")
        if user_input:
            self._target = user_input["target"]
            return await self.async_step_sensor()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required("target"): vol.In(choices)}),
        )

    async def async_step_sensor(self, user_input=None):
        entry = self._get_entry()
        target = entry.data.get("controls", {}).get(self._target)
        if (
            not target
            or target["type"] != "feed"
            or any(
                sub.data["target"] == self._target for sub in entry.subentries.values()
            )
        ):
            return self.async_abort(reason="no_values")
        unit, device_class = UNITS[target["unit"]]
        title = target.get("name") or self._target
        if user_input:
            return self.async_create_entry(
                title=title,
                unique_id=self._target,
                data={**user_input, "unit": target["unit"], "target": self._target},
            )
        filters = {"domain": "sensor"}
        if device_class:
            filters["device_class"] = device_class
        return self.async_show_form(
            step_id="sensor",
            description_placeholders={"name": title, "unit": unit or "–"},
            data_schema=vol.Schema(
                {
                    vol.Required("entity_id"): EntitySelector(
                        EntitySelectorConfig(**filters)
                    ),
                    vol.Required("age", default=300): vol.All(
                        vol.Coerce(int), vol.Range(min=1, max=86400)
                    ),
                }
            ),
        )
