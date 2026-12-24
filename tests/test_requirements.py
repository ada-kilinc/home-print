"""Home Print shares Core's IPP library instead of installing its own (#13)."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant.loader import async_get_integration
from homeassistant.requirements import async_get_integration_with_requirements


async def test_ipp_library_comes_from_core(hass):
    """pyipp and aioipp both install the ``pyipp`` module.

    Pinning either one overwrites the copy Core's ipp integration needs, so
    exactly what Core asks for, and nothing else, may be installed.
    """
    core_ipp = await async_get_integration(hass, "ipp")
    hass.config.skip_pip = False
    requested: list[str] = []

    def install(requirement, **_kwargs):
        requested.append(requirement)
        return True

    with (
        patch("homeassistant.util.package.is_installed", return_value=False),
        patch("homeassistant.util.package.install_package", side_effect=install),
    ):
        integration = await async_get_integration_with_requirements(hass, "home_print")

    assert not [r for r in integration.requirements if "ipp" in r]
    assert [r for r in requested if "ipp" in r] == core_ipp.requirements
    # Only its library is needed; Core's integration itself must stay off.
    assert "ipp" not in hass.config.components
