"""Serve bundled dashboard resources and install bundled blueprints."""

import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig

from .core import VERSION

_LOGGER = logging.getLogger(__name__)

ROOT = Path(__file__).parent
CARD_URL = "/react_health/frontend/therapy-card.js"


def install_blueprints(config_directory):
    destination = (
        Path(config_directory)
        / "blueprints"
        / "automation"
        / "react_health"
    )

    destination.mkdir(parents=True, exist_ok=True)

    for source in (ROOT / "blueprints").glob("*.yaml"):
        target = destination / source.name

        try:
            with target.open("xb") as stream:
                stream.write(source.read_bytes())

        except FileExistsError:
            # Never overwrite an existing user-modified blueprint.
            continue


async def async_setup_resources(hass):
    if hass.data.get("react_health_resources_registered"):
        return

    await hass.http.async_register_static_paths([
        StaticPathConfig(
            CARD_URL,
            str(ROOT / "frontend" / "therapy-card.js"),
            False,
        )
    ])

    try:
        add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")

    except KeyError:
        _LOGGER.warning(
            "Automatic card loading unavailable. "
            "Register %s as a dashboard JavaScript module.",
            CARD_URL,
        )

    hass.data["react_health_resources_registered"] = True

    try:
        await hass.async_add_executor_job(
            install_blueprints,
            hass.config.config_dir,
        )

    except OSError:
        _LOGGER.warning(
            "Unable to install bundled React Health blueprints. "
            "Existing automations have not been modified."
        )
