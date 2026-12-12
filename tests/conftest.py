"""Load this repository as a custom integration."""

import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from custom_components.coldplate.client import catalogue


@pytest.fixture
def demo():
    return json.loads((Path(__file__).parent / "fixtures/demo.json").read_text())


@pytest.fixture
def config(demo):
    return {
        "host": "192.168.1.42",
        "port": 3184,
        "api_key": "000102030405060708090a0b0c0d0e0f",
        "info": {
            "instance": "0123456789ab",
            "name": "Desk",
            "version": "0.5.0",
            "scopes": ["read"],
            "devices": [{"id": "d-1234abcd", "model": "OCTO", "firmware": 1021}],
        },
        "catalogue": catalogue(demo["catalogue"]),
    }


@pytest.fixture
def offline():
    with patch(
        "custom_components.coldplate.coordinator.Client.connect",
        AsyncMock(side_effect=OSError),
    ) as connect:
        yield connect


@pytest.fixture(autouse=True)
def enable_integration(enable_custom_integrations):
    pass
