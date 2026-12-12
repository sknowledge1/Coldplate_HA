"""Coldplate v1 protocol, locality and tamper detection."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.coldplate.client import (
    Client,
    ColdplateError,
    local_address,
    parse_pairing,
)


@pytest.fixture
def client():
    return Client(
        MagicMock(trust_env=False),
        "http://127.0.0.1:3184",
        bytes(range(16)),
        "1-0123456789abcdef",
        "00112233445566778899aabbccddeeff",
    )


def test_rust_vectors(client):
    headers, signature = client.authorization("GET", "/api/1/info", b"")
    assert (
        signature == "61f2bc888f93e1a2c6f1a37c30c7184f27f86364e5c88fab0ee6adec53efd6d3"
    )
    assert (
        headers["Authorization"]
        == f"Coldplate-API {client.name} {client.number} 1 {signature}"
    )
    response = MagicMock(
        status=200,
        headers={
            "X-Coldplate-Signature": "9f5f83e17f0a04919ef3418217c448df4b519ad41a5806c5090d96849165c6e8",
        },
    )
    client.verify(response, signature, b'{"ok":true}')
    with pytest.raises(ColdplateError):
        client.verify(response, signature, b'{"ok":false}')
    _, signature = client.authorization(
        "POST", "/api/1/alive", b'{"number":"5e1f0c9a"}'
    )
    assert (
        signature == "62ca551212bde24934c252109607c4dc00b958ac08e3521d492645dabda357c2"
    )


async def test_frame(client):
    raw = b'event: alive\nid: 1.f50750f2eee26033340c6b0e4354b574a7f4019b795177c2c0537775d2075913\ndata: {"number":"5e1f0c9a"}\n\n'
    response = MagicMock()
    response.content.readline = AsyncMock(side_effect=raw.splitlines(True))
    assert await client._frame(response, 1) == ("alive", {"number": "5e1f0c9a"})
    for count, frame in [
        (2, raw),
        (1, raw.replace(b"5e1f", b"5e2f")),
        (1, raw.replace(b"alive", b"state")),
    ]:
        response.content.readline = AsyncMock(side_effect=frame.splitlines(True))
        with pytest.raises(ColdplateError):
            await client._frame(response, count)


@pytest.mark.parametrize(
    "ip",
    [
        "0.0.0.0",
        "8.8.8.8",
        "100.64.0.1",
        "172.32.0.1",
        "198.51.100.1",
        "224.0.0.1",
        "255.255.255.255",
    ],
)
async def test_public_and_special_networks_refused(ip):
    with pytest.raises(ColdplateError, match="not_local"):
        await local_address(ip)


async def test_mixed_dns_answers_and_redirect(client, config):
    resolve = AsyncMock(
        return_value=[
            (None, None, None, None, (ip, 0)) for ip in ["192.168.1.2", "203.0.113.1"]
        ]
    )
    with patch.object(asyncio.get_running_loop(), "getaddrinfo", resolve):
        with pytest.raises(ColdplateError, match="not_local"):
            await Client.connect(client.http, {**config, "host": "pc.local"})
        client.http.request.assert_not_called()
        resolve.return_value.pop()
        response = client.http.request.return_value.__aenter__.return_value
        response.status = 302
        with pytest.raises(ColdplateError):
            await Client.connect(client.http, {**config, "host": "pc.local"})
        assert client.http.request.call_count == 1
        assert client.http.request.call_args.args == (
            "GET",
            "http://192.168.1.2:3184/api",
        )
        assert client.http.request.call_args.kwargs["allow_redirects"] is False
        client.http.trust_env = True
        with pytest.raises(ColdplateError, match="not_local"):
            await Client.connect(client.http, config)


@pytest.mark.parametrize(
    "host", ["https://example.org", "pc/abc", "user@pc", "::1", "pc#foo", "pc?x=1"]
)
def test_invalid_pairing(host):
    with pytest.raises(ColdplateError):
        parse_pairing(f"coldplate:1:{host}:3184:{'0' * 32}")


async def test_live_challenge(client, monkeypatch):
    monkeypatch.setattr("custom_components.coldplate.client.HEARTBEAT", 0.01)
    monkeypatch.setattr("custom_components.coldplate.client.MAX_AGE", 0.15)
    response = client.http.get.return_value.__aenter__.return_value
    response.content_type = "text/event-stream"
    response.status = 200
    sig = client.sign("request", "1\nGET\n/api/1/events", b"")
    response.headers = {
        "X-Coldplate-Signature": client.sign("answer", f"{sig}\n200", b"")
    }

    async def no_frame():
        await asyncio.Future()

    response.content.readline = no_frame
    with patch.object(Client, "request", AsyncMock(return_value={"ok": True})) as send:
        with pytest.raises(ColdplateError, match="cannot_connect"):
            await anext(client.events())
        assert send.await_count == 1
        assert send.call_args.args[:2] == ("POST", "/api/1/alive")
