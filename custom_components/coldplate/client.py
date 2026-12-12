"""Read the signed Coldplate v1 stream over a local IPv4 connection."""

import asyncio
import hashlib
import hmac
import json
import math
import re
import secrets
import socket
from collections.abc import AsyncIterator
from contextlib import aclosing
from dataclasses import dataclass, field
from ipaddress import IPv4Address, IPv4Network
from typing import Any

from aiohttp import ClientResponse, ClientSession, ClientTimeout

type Object = dict[str, Any]
NETWORKS = tuple(
    IPv4Network(net)
    for net in (
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
        "127.0.0.0/8",
        "169.254.0.0/16",
    )
)
REQUEST_TIMEOUT = ClientTimeout(total=10)
STREAM_TIMEOUT = ClientTimeout(total=None, sock_connect=8, connect=10, sock_read=45)
MAX_SIZE = 2**21
HEARTBEAT = 25
MAX_AGE = 45


class ColdplateError(Exception):
    """Carry only a known, non-sensitive reason."""

    def __init__(self, code: str = "invalid_response") -> None:
        super().__init__(code)
        self.code = code


def credentials(host: str, port: int, key: str) -> Object:
    """Validate fields without retaining the original pairing string."""
    host = host.strip()
    if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,252}", host):
        raise ColdplateError("invalid_host")
    if not 1024 <= port <= 65535 or not re.fullmatch(r"[0-9a-fA-F]{32}", key.strip()):
        raise ColdplateError("invalid_pairing")
    return {"host": host, "port": port, "api_key": key.strip().lower()}


def parse_pairing(value: str) -> Object:
    """Accept only Coldplate's versioned format."""
    match = re.fullmatch(
        r"coldplate:1:([^:]+):([0-9]{1,5}):([0-9a-fA-F]{32})", value.strip()
    )
    if not match:
        raise ColdplateError("invalid_pairing")
    return credentials(match[1], int(match[2]), match[3])


async def local_address(host: str) -> IPv4Address:
    """Check all IPv4 answers once and pin the numeric destination for this session."""
    try:
        addresses = [IPv4Address(host)]
    except ValueError:
        async with asyncio.timeout(8):
            results = await asyncio.get_running_loop().getaddrinfo(
                host, None, family=socket.AF_INET, type=socket.SOCK_STREAM
            )
        addresses = [IPv4Address(result[4][0]) for result in results]
    if not addresses or any(not any(ip in net for net in NETWORKS) for ip in addresses):
        raise ColdplateError("not_local")
    return addresses[0]


def decode(raw: bytes) -> Object:
    """Decode one bounded JSON object."""
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise ColdplateError() from exc
    if not isinstance(data, dict):
        raise ColdplateError()
    return data


async def body(response: ClientResponse) -> bytes:
    """Limit responses even when no Content-Length was supplied."""
    data = bytearray()
    async for chunk in response.content.iter_chunked(65536):
        data.extend(chunk)
        if len(data) > MAX_SIZE:
            raise ColdplateError()
    return bytes(data)


async def check_status(response: ClientResponse) -> None:
    """Treat unsigned refusals as retryable hints."""
    if response.status == 200:
        return
    if response.status == 404:
        raise ColdplateError("unsupported")
    if response.status in (401, 403, 503):
        code = decode(await body(response)).get("code")
        if code in ("bad-key", "switched-off", "not-near", "busy", "no-session"):
            raise ColdplateError(code.replace("-", "_"))
    raise ColdplateError()


@dataclass(slots=True)
class Client:
    """One authenticated session. Create a fresh client for each reconnect."""

    http: ClientSession
    base: str = field(repr=False)
    key: bytes = field(repr=False)
    name: str = ""
    number: str = field(default_factory=lambda: secrets.token_hex(16))
    count: int = 0
    seen: int = 0

    @classmethod
    async def connect(cls, http: ClientSession, config: Object) -> Client:
        """Negotiate v1 without trusting the unsigned session name."""
        if http.trust_env:
            raise ColdplateError("not_local")
        dest = await local_address(config["host"])
        client = cls(
            http, f"http://{dest}:{config['port']}", bytes.fromhex(config["api_key"])
        )
        version = (await client.request("GET", "/api", signed=False)).get("api")
        if not isinstance(version, dict) or version.get("min") != 1:
            raise ColdplateError("unsupported")
        name = (await client.request("POST", "/api/1/begin", signed=False)).get(
            "session"
        )
        if not isinstance(name, str) or not re.fullmatch(
            r"[1-9][0-9]{0,19}-[0-9a-f]{16}", name
        ):
            raise ColdplateError()
        client.name = name
        return client

    def sign(self, kind: str, fields: str, data: bytes) -> str:
        """Sign bytes, including the final newline of the header."""
        prefix = f"coldplate-api-1 {kind}\n{self.name}\n{self.number}\n{fields}\n"
        return hmac.new(self.key, prefix.encode() + data, hashlib.sha256).hexdigest()

    def authorization(
        self, method: str, path: str, data: bytes
    ) -> tuple[dict[str, str], str]:
        """Allocate a count exactly once per request."""
        self.count += 1
        signature = self.sign("request", f"{self.count}\n{method}\n{path}", data)
        value = f"Coldplate-API {self.name} {self.number} {self.count} {signature}"
        return {"Authorization": value}, signature

    def verify(self, response: ClientResponse, signature: str, data: bytes) -> None:
        """Authenticate an answer against the exact request."""
        expected = self.sign("answer", f"{signature}\n{response.status}", data)
        actual = response.headers.get("X-Coldplate-Signature", "")
        if not actual.isascii() or not hmac.compare_digest(actual, expected):
            raise ColdplateError()

    async def request(
        self, method: str, path: str, data: bytes = b"", *, signed: bool = True
    ) -> Object:
        """No name lookup, redirects, proxy or decompression on the wire."""
        headers, signature = (
            self.authorization(method, path, data) if signed else ({}, "")
        )
        async with self.http.request(
            method,
            self.base + path,
            headers=headers,
            data=data or None,
            allow_redirects=False,
            auto_decompress=False,
            timeout=REQUEST_TIMEOUT,
        ) as response:
            if (
                path == "/api/1/command"
                and response.status != 200
                and "X-Coldplate-Signature" in response.headers
            ):
                raw = await body(response)
                self.verify(response, signature, raw)
                raise ColdplateError(reason(decode(raw)))
            await check_status(response)
            raw = await body(response)
            if signed:
                self.verify(response, signature, raw)
            return decode(raw)

    async def command(self, action: str, **fields: Any) -> None:
        """Use a verified frame from this connection. Never retry a write."""
        if not self.seen:
            raise ColdplateError("stale")
        payload = json.dumps(
            {"do": action, "seen": self.seen, **fields}, allow_nan=False
        ).encode()
        result = await self.request("POST", "/api/1/command", payload)
        if result.get("ok") is not True:
            raise ColdplateError(reason(result))

    async def info(self) -> Object:
        """Only a verified info answer establishes identity."""
        data = await self.request("GET", "/api/1/info")
        if (
            not isinstance(data.get("instance"), str)
            or not re.fullmatch(r"[0-9a-f]{12}", data["instance"])
            or not isinstance(data.get("scopes"), list)
            or "read" not in data["scopes"]
            or not isinstance(data.get("devices"), list)
            or not all(
                isinstance(d, dict) and isinstance(d.get("id"), str)
                for d in data["devices"]
            )
            or not isinstance(data.get("name", ""), str)
        ):
            raise ColdplateError()
        return data

    async def _frame(self, response: ClientResponse, count: int) -> tuple[str, Object]:
        """Verify contiguous frame numbers and payload bytes before parsing JSON."""
        try:
            lines = [await response.content.readline() for _ in range(4)]
        except (ValueError, RecursionError) as exc:
            raise ColdplateError() from exc
        event, identity, payload, end = lines
        if not (
            end == b"\n"
            and re.fullmatch(rb"event: [a-z0-9_-]+\n", event)
            and identity.startswith(f"id: {count}.".encode())
            and payload.startswith(b"data: ")
            and len(payload) <= MAX_SIZE
        ):
            raise ColdplateError()
        topic = event[7:-1].decode("ascii")
        raw = payload[6:-1]
        expected = self.sign("frame", f"{count}\n{topic}", raw)
        if not hmac.compare_digest(identity, f"id: {count}.{expected}\n".encode()):
            raise ColdplateError()
        return topic, decode(raw)

    async def events(self) -> AsyncIterator[tuple[str, Object]]:
        """Bound silence and require an echoed random challenge even on busy streams."""
        path = "/api/1/events"
        headers, signature = self.authorization("GET", path, b"")
        async with self.http.get(
            self.base + path,
            headers=headers,
            allow_redirects=False,
            auto_decompress=False,
            read_bufsize=MAX_SIZE,
            timeout=STREAM_TIMEOUT,
        ) as response:
            await check_status(response)
            self.verify(response, signature, b"")
            if response.content_type != "text/event-stream":
                raise ColdplateError()
            clock = asyncio.get_running_loop().time
            due, silence = clock() + HEARTBEAT, clock() + MAX_AGE
            challenge = None
            count = 1
            pending = asyncio.create_task(self._frame(response, count))
            try:
                while True:
                    deadline = min(due, silence)
                    await asyncio.wait([pending], timeout=max(0, deadline - clock()))
                    if clock() >= silence or (challenge and clock() >= due):
                        raise ColdplateError("cannot_connect")
                    if clock() >= due:
                        challenge = secrets.token_hex(16)
                        due = clock() + MAX_AGE
                        reply = await self.request(
                            "POST",
                            "/api/1/alive",
                            json.dumps({"number": challenge}).encode(),
                        )
                        if reply.get("ok") is not True:
                            raise ColdplateError()
                    if not pending.done():
                        continue
                    topic, data = pending.result()
                    silence = clock() + MAX_AGE
                    if (
                        challenge
                        and topic == "alive"
                        and data.get("number") == challenge
                    ):
                        challenge = None
                        due = clock() + HEARTBEAT
                    if topic == "bye":
                        return
                    self.seen = count
                    yield topic, data
                    count += 1
                    pending = asyncio.create_task(self._frame(response, count))
            finally:
                self.seen = 0
                pending.cancel()
                await asyncio.gather(pending, return_exceptions=True)


def reason(data: Object) -> str:
    code = data.get("code")
    if isinstance(code, str) and re.fullmatch(r"[a-z-]{1,32}", code):
        return code.replace("-", "_")
    return "invalid_response"


def controls(data: Object, info: Object) -> dict[str, Object]:
    """Only expose well-formed capabilities in a granted scope."""
    result = {}
    scopes = info.get("scopes", [])
    items = data.get("controls")
    if not isinstance(items, list):
        return result
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            continue
        key, kind = item["id"], item.get("type")
        if ("values" if kind == "feed" else "control") not in scopes:
            continue
        if kind == "select" and key == "host/coldplate/global-profile":
            options = item.get("options")
            if (
                not isinstance(options, list)
                or not options
                or not all(
                    isinstance(o, dict)
                    and type(o.get("key")) is int
                    and 1 <= o["key"] <= 16
                    and isinstance(o.get("name"), str)
                    for o in options
                )
            ):
                continue
        elif kind in ("feed", "number"):
            prefix = "remote" if kind == "feed" else "input"
            if (
                not re.fullmatch(rf"host/{prefix}/[A-Za-z0-9-]{{1,32}}", key)
                or not isinstance(item.get("name", ""), str)
                or not isinstance(item.get("unit"), str)
            ):
                continue
            if (
                not all(
                    type(item.get(n)) in (int, float)
                    and abs(item[n]) <= 1e15
                    and math.isfinite(item[n])
                    for n in ("min", "max")
                )
                or item["min"] >= item["max"]
            ):
                continue
            if kind == "number" and not (
                type(item.get("step")) in (int, float) and 0 < item["step"] <= 1e15
            ):
                continue
            if kind == "feed" and not (
                type(item.get("age")) is int and 1 <= item["age"] <= 600
            ):
                continue
        else:
            continue
        result[key] = item
    return result


def catalogue(data: Object) -> list[Object]:
    """Keep known item fields, skipping unusable catalogue entries."""
    items = data.get("values")
    if not isinstance(items, list):
        raise ColdplateError()
    return [
        item
        for item in items
        if isinstance(item, dict)
        and isinstance(item.get("id"), str)
        and isinstance(item.get("kind"), str)
        and isinstance(item.get("device", ""), str)
        and isinstance(item.get("name", ""), str)
        and isinstance(item.get("unit", ""), str)
        and isinstance(item.get("fan", 0), int)
        and (item.get("shown") is True or item.get("extra") is True)
    ]


async def probe(http: ClientSession, config: Object) -> Object:
    """Test the key and capture the first catalogue for offline starts."""
    async with asyncio.timeout(20):
        client = await Client.connect(http, config)
        info = await client.info()
        async with aclosing(client.events()) as events:
            async for topic, data in events:
                if topic == "catalogue":
                    result = {"info": info, "catalogue": catalogue(data)}
                    if "controls" in data:
                        result["controls"] = controls(data, info)
                    return result
    raise ColdplateError()
