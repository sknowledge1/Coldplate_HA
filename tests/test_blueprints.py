"""Validate the installed automation after resolving blueprint inputs."""

from pathlib import Path

import pytest
from homeassistant.components.automation.config import (
    AUTOMATION_BLUEPRINT_SCHEMA,
    async_validate_config_item,
)
from homeassistant.components.blueprint.models import Blueprint, BlueprintInputs
from homeassistant.util.yaml import load_yaml

ACTION = [
    {"action": "persistent_notification.create", "data": {"message": "Coldplate"}}
]


def test_blueprint_import_links():
    """Keep the guide's import links in sync with each blueprint and its path."""
    guide = Path("docs/monitoring.md").read_text(encoding="utf-8")
    repo = "https://github.com/sknowledge1/Coldplate_HA/blob/main"
    for path in Path("blueprints/automation/coldplate").glob("*.yaml"):
        url = load_yaml(path)["blueprint"]["source_url"]
        assert url == f"{repo}/{path.as_posix()}"
        assert f"]({url})" in guide


@pytest.mark.parametrize(
    ("name", "inputs"),
    [
        ("alarm", {"alarm": "binary_sensor.octo_alarm", "notify": ACTION}),
        (
            "quiet-at-night",
            {
                "profile": "select.desk_global_profile",
                "quiet": "2 · Quiet",
                "daytime": "1 · Day",
            },
        ),
        (
            "lost-or-no-flow",
            {"connected": "binary_sensor.desk_octo_connected", "notify": ACTION},
        ),
        (
            "lost-or-no-flow",
            {
                "connected": "binary_sensor.desk_octo_connected",
                "flow": "sensor.octo_flow",
                "notify": ACTION,
            },
        ),
        (
            "warm-coolant",
            {
                "coolant": "sensor.octo_water_temperature",
                "threshold": 34,
                "cooling": ACTION,
            },
        ),
    ],
)
async def test_blueprint(hass, name, inputs):
    path = Path("blueprints/automation/coldplate") / f"{name}.yaml"
    data = await hass.async_add_executor_job(load_yaml, path)
    blueprint = Blueprint(
        data,
        path=str(path),
        expected_domain="automation",
        schema=AUTOMATION_BLUEPRINT_SCHEMA,
    )
    assert not blueprint.validate()
    instance = BlueprintInputs(
        blueprint, {"use_blueprint": {"path": str(path), "input": inputs}}
    )
    instance.validate()
    config = instance.async_substitute()
    assert await async_validate_config_item(hass, "automation", config)
