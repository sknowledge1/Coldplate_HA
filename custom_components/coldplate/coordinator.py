"""Restore the catalogue and follow one authenticated stream per entry."""

import asyncio
import logging
from contextlib import aclosing
from time import monotonic

from aiohttp import ClientError
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .bindings import Bindings
from .client import Client, ColdplateError, Object, catalogue, controls
from .const import CATALOGUE, DOMAIN, INFO

_LOGGER = logging.getLogger(__name__)
type ColdplateEntry = ConfigEntry[Coordinator]
REPAIRS = ("not_near", "switched_off", "unsupported", "not_local", "wrong_instance")


def identifier(item: Object) -> str:
    """Namespace hardware values independently of each device's display name."""
    return f"{item['device']}_{item['id']}" if "device" in item else item["id"]


class Coordinator(DataUpdateCoordinator[Object]):
    """Keep the service, hardware and individual reading states distinct."""

    def __init__(self, hass: HomeAssistant, entry: ColdplateEntry) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, config_entry=entry)
        self.entry = entry
        self.instance = entry.data[INFO]["instance"]
        self.info = entry.data[INFO]
        self.items = {identifier(i): i for i in entry.data[CATALOGUE]}
        self.data = {}
        self.online = False
        self.bad_since = None
        self.repair = None
        self.revision = 0
        self.client: Client | None = None
        self.controls = dict(entry.data.get("controls", {}))
        self.bindings = Bindings(self)
        self.refusal: str | None = None

    @callback
    def register_devices(self) -> None:
        """Register the hub before its controllers, and controllers before outputs."""
        registry = dr.async_get(self.hass)
        hub = (DOMAIN, self.instance)
        service = registry.async_get_or_create(
            config_entry_id=self.entry.entry_id,
            identifiers={hub},
            name=self.info.get("name") or "Coldplate",
            model="Coldplate",
            sw_version=self.info.get("version"),
        )
        for device in self.devices:
            parent = (DOMAIN, f"{self.instance}_{device}")
            metadata = next((d for d in self.info["devices"] if d["id"] == device), {})
            controller = registry.async_get_or_create(
                config_entry_id=self.entry.entry_id,
                identifiers={parent},
                name=metadata.get("model", "OCTO"),
                manufacturer="Aqua Computer",
                model=metadata.get("model", "OCTO"),
                sw_version=str(metadata["firmware"])
                if "firmware" in metadata
                else None,
                via_device_id=service.id,
            )
            fans = {
                i["fan"]: i
                for i in self.items.values()
                if i.get("device") == device and "fan" in i
            }
            for fan, item in fans.items():
                registry.async_get_or_create(
                    config_entry_id=self.entry.entry_id,
                    identifiers={(DOMAIN, f"{parent[1]}_fan{fan}")},
                    name=item.get("name") or f"Fan {fan}",
                    via_device_id=controller.id,
                )

    @property
    def devices(self) -> set[str]:
        return {d["id"] for d in self.info["devices"]} | {
            i["device"] for i in self.items.values() if "device" in i
        }

    @callback
    def _save(
        self,
        info: Object,
        items: list[Object],
        state: Object,
        granted: dict[str, Object],
    ) -> None:
        """An absent controller or host sensor may return with the same IDs."""
        connected = {
            d for d, value in state["devices"].items() if value.get("connected")
        }
        kept = {k: i for k, i in self.items.items() if i.get("device") not in connected}
        kept.update((identifier(i), i) for i in items)
        if self.info == info and kept == self.items and granted == self.controls:
            return
        self.info = info
        self.items = kept
        self.controls = granted
        self.revision += 1
        self.register_devices()
        self.hass.config_entries.async_update_entry(
            self.entry,
            data={
                **self.entry.data,
                INFO: info,
                CATALOGUE: list(kept.values()),
                "controls": granted,
            },
        )

    @callback
    def set_repair(self, code: str | None) -> None:
        if code == self.repair:
            return
        if self.repair:
            ir.async_delete_issue(self.hass, DOMAIN, self.entry.entry_id)
        self.repair = code
        if code:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                self.entry.entry_id,
                config_entry_id=self.entry.entry_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=code,
                translation_placeholders={"name": self.entry.title},
            )

    @callback
    def failed(self, code: str) -> None:
        """One unsigned refusal cannot invalidate stored credentials."""
        if code in REPAIRS:
            self.set_repair(code)
        if code != "bad_key":
            self.bad_since = None
        elif self.bad_since is None:
            self.bad_since = monotonic()
        elif monotonic() - self.bad_since >= 180:
            self.entry.async_start_reauth(self.hass)

    async def command(self, action: str, **fields) -> None:
        """Surface authenticated refusals without putting names in logs."""
        if not self.online or self.client is None:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="offline"
            )
        try:
            await self.client.command(action, **fields)
        except (ClientError, OSError, TimeoutError, ColdplateError) as exc:
            self.refusal = (
                exc.code if isinstance(exc, ColdplateError) else "cannot_connect"
            )
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="refused",
                translation_placeholders={"reason": self.refusal.replace("_", " ")},
            ) from None
        self.refusal = None

    async def listen(self) -> None:
        """Reconnect without preventing Home Assistant from starting offline."""
        delay = 5
        logged = False
        while True:
            try:
                client = await Client.connect(
                    async_get_clientsession(self.hass), self.entry.data
                )
                info = await client.info()
                if info["instance"] != self.instance:
                    raise ColdplateError("wrong_instance")
                self.bad_since = None
                self.set_repair(None)
                for flow in self.entry.async_get_active_flows(
                    self.hass, {SOURCE_REAUTH}
                ):
                    self.hass.config_entries.flow.async_abort(flow["flow_id"])
                pending = None
                granted = {}
                self.client = client
                async with aclosing(client.events()) as events:
                    async for topic, data in events:
                        if topic == CATALOGUE:
                            pending = catalogue(data)
                            granted = controls(data, info)
                            if self.online:
                                self._save(info, pending, self.data, granted)
                                self.bindings.refresh()
                                self.async_update_listeners()
                        elif topic == "state":
                            if (
                                not isinstance(data.get("values"), dict)
                                or not isinstance(data.get("devices"), dict)
                                or not all(
                                    isinstance(d, dict)
                                    and isinstance(d.get("values"), dict)
                                    for d in data["devices"].values()
                                )
                            ):
                                raise ColdplateError()
                            if pending is not None:
                                self._save(info, pending, data, granted)
                                pending = None
                            if logged:
                                _LOGGER.info("Coldplate is reachable again")
                                logged = False
                            if not self.online:
                                self.online = True
                                self.bindings.reconnected()
                            delay = 5
                            self.async_set_updated_data(data)
            except ColdplateError as error:
                self.failed(error.code)
            except ClientError, OSError, TimeoutError:
                self.failed("cannot_connect")
            finally:
                self.client = None
            if self.online:
                self.online = False
                self.async_set_updated_data({})
            if not logged:
                _LOGGER.info("Coldplate is unavailable. Reconnecting locally")
                logged = True
            await asyncio.sleep(delay)
            delay = min(15, delay * 2)
