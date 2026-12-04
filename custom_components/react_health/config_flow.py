"""UI setup using the user's own email/password account."""
import hashlib

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from .core import AuthError, Client, TransportError, TOKEN_TYPES

DOMAIN = "react_health"


def account_key(username):
    return hashlib.sha256(username.strip().casefold().encode()).hexdigest()


def schema(default_token="id"):
    return vol.Schema({
        vol.Required("username"): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.EMAIL)),
        vol.Required("password"): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
        vol.Required("token_type", default=default_token): vol.In(TOKEN_TYPES),
    })


class ReactHealthConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _validate(self, data):
        if not data["username"].strip() or not data["password"]:
            return "invalid_auth"
        try:
            client = Client(data["username"], data["password"], data["token_type"])
            await self.hass.async_add_executor_job(client.authenticate)
        except AuthError:
            return "invalid_auth"
        except TransportError:
            return "cannot_connect"
        return None

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            await self.async_set_unique_id(account_key(user_input["username"]))
            self._abort_if_unique_id_configured()
            error = await self._validate(user_input)
            if not error:
                return self.async_create_entry(title="React Health", data=user_input)
            errors["base"] = error
        return self.async_show_form(step_id="user", data_schema=schema(), errors=errors)

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        entry = self._get_reauth_entry()
        errors = {}
        if user_input is not None:
            if account_key(user_input["username"]) != entry.unique_id:
                errors["base"] = "wrong_account"
            else:
                error = await self._validate(user_input)
                if not error:
                    return self.async_update_reload_and_abort(entry, data_updates=user_input)
                errors["base"] = error
        return self.async_show_form(step_id="reauth_confirm", data_schema=schema(entry.data["token_type"]), errors=errors)
