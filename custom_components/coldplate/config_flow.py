"""Set up, move or reauthenticate a Coldplate instance."""

from typing import Any

import probatio as vol
from aiohttp import ClientError
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_KEY, CONF_HOST, CONF_PORT
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .client import ColdplateError, credentials, parse_pairing, probe
from .const import DOMAIN, INFO, PAIRING

SECRET = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
PORT = vol.All(vol.Coerce(int), vol.Range(min=1024, max=65535))


class ColdplateFlow(ConfigFlow, domain=DOMAIN):
    """Pair by string or by individual fields."""

    VERSION = 1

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
            step_id=step, data_schema=vol.Schema(schema), errors=errors
        )
