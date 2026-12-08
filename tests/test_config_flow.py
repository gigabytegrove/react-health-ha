"""Offline tests of the config-flow methods with Home Assistant doubles."""

import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).resolve().parents[1] / "custom_components/react_health"


def load_flow():
    """Load the real flow without requiring a Home Assistant installation."""
    package = ModuleType("_react_health_flow_test")
    package.__path__ = [str(ROOT)]
    core = ModuleType(package.__name__ + ".core")
    core.AuthError = type("AuthError", (Exception,), {})
    core.TransportError = type("TransportError", (Exception,), {})
    core.Client = Mock()

    class ConfigFlow:
        def __init_subclass__(cls, **kwargs):
            super().__init_subclass__()

    class Required(str):
        def __new__(cls, key, default=None):
            result = super().__new__(cls, key)
            result.default = default
            return result

    modules = {
        package.__name__: package,
        core.__name__: core,
        "voluptuous": SimpleNamespace(Required=Required, Schema=lambda fields: fields),
        "homeassistant": SimpleNamespace(config_entries=SimpleNamespace(
            ConfigFlow=ConfigFlow, OptionsFlowWithReload=ConfigFlow,
        )),
        "homeassistant.core": SimpleNamespace(callback=lambda fn: fn),
        "homeassistant.helpers": SimpleNamespace(selector=SimpleNamespace(
            TextSelector=lambda config: config,
            TextSelectorConfig=lambda **kwargs: kwargs,
            TextSelectorType=SimpleNamespace(EMAIL="email", PASSWORD="password"),
        )),
    }
    name = package.__name__ + ".config_flow"
    spec = importlib.util.spec_from_file_location(name, ROOT / "config_flow.py")
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, modules):
        spec.loader.exec_module(module)
    return module


class ConfigFlowTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.module = load_flow()
        self.flow = self.module.ReactHealthConfigFlow()
        self.flow.async_show_form = Mock(side_effect=lambda **kwargs: kwargs)
        self.flow.async_create_entry = Mock(side_effect=lambda **kwargs: kwargs)
        self.flow.async_set_unique_id = AsyncMock()
        self.flow._abort_if_unique_id_configured = Mock()
        self.flow._validate = AsyncMock(return_value=None)
        self.account = {"username": "user@example.invalid", "password": "test"}

    async def test_first_screen_only_contains_unchecked_notice(self):
        form = await self.flow.async_step_user()
        self.assertEqual(form["step_id"], "user")
        self.assertEqual(list(form["data_schema"]), [self.module.ACKNOWLEDGE])
        self.assertIs(next(iter(form["data_schema"])).default, False)
        self.flow._validate.assert_not_awaited()

    async def test_missing_or_false_acknowledgment_blocks_setup(self):
        for value in ({}, {self.module.ACKNOWLEDGE: False}, {self.module.ACKNOWLEDGE: 1}):
            form = await self.flow.async_step_user(value)
            self.assertEqual(form["step_id"], "user")
            self.assertEqual(form["errors"][self.module.ACKNOWLEDGE], "medical_notice_required")
        self.flow._validate.assert_not_awaited()
        self.flow.async_set_unique_id.assert_not_awaited()
        self.flow.async_create_entry.assert_not_called()

    async def test_account_step_cannot_bypass_notice(self):
        result = await self.flow.async_step_account(self.account)
        self.assertEqual(result["step_id"], "user")
        self.flow._validate.assert_not_awaited()
        self.flow.async_create_entry.assert_not_called()

    async def test_acceptance_then_authentication_and_persistence(self):
        form = await self.flow.async_step_user({self.module.ACKNOWLEDGE: True})
        self.assertEqual(form["step_id"], "account")
        self.assertEqual(set(form["data_schema"]), {"username", "password"})
        self.flow._validate.assert_not_awaited()
        entry = await self.flow.async_step_account(self.account)
        self.flow._validate.assert_awaited_once_with(self.account)
        self.assertEqual(entry["data"][self.module.NOTICE_KEY], self.module.NOTICE_VERSION)
        self.assertNotIn(self.module.ACKNOWLEDGE, entry["data"])

    async def test_failed_authentication_retries_account_screen(self):
        await self.flow.async_step_user({self.module.ACKNOWLEDGE: True})
        self.flow._validate.return_value = "invalid_auth"
        form = await self.flow.async_step_account(self.account)
        self.assertEqual(form["step_id"], "account")
        self.assertEqual(form["errors"], {"base": "invalid_auth"})
        self.flow.async_create_entry.assert_not_called()

    async def test_acknowledgment_does_not_leak_to_new_flow(self):
        await self.flow.async_step_user({self.module.ACKNOWLEDGE: True})
        new_flow = self.module.ReactHealthConfigFlow()
        new_flow.async_show_form = Mock(side_effect=lambda **kwargs: kwargs)
        self.assertEqual((await new_flow.async_step_account(self.account))["step_id"], "user")

    def test_translations_match_runtime_notice(self):
        strings = json.loads((ROOT / "strings.json").read_text())
        english = json.loads((ROOT / "translations/en.json").read_text())
        self.assertEqual(strings, english)
        user = strings["config"]["step"]["user"]
        # The isolated import is removed by patch.dict; load the real constant.
        spec = importlib.util.spec_from_file_location("notice_test", ROOT / "presentation.py")
        presentation = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(presentation)
        self.assertIn(presentation.MEDICAL_DISCLAIMER, user["description"])
        self.assertEqual(set(user["data"]), {self.module.ACKNOWLEDGE})
        self.assertEqual(set(strings["config"]["step"]["account"]["data"]), {"username", "password"})


if __name__ == "__main__":
    unittest.main()
