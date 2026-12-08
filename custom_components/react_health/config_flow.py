"""React Health account setup and medical notice acknowledgment."""

import hashlib
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .core import AuthError, Client, TransportError
from .presentation import NOTICE_KEY, NOTICE_VERSION

DOMAIN = "react_health"
ACKNOWLEDGE = "acknowledge_medical_notice"


def account_key(username):
    return hashlib.sha256(
        username.strip().casefold().encode()
    ).hexdigest()


def schema(*, include_notice=False):
    fields = {
        vol.Required("username"): selector.TextSelector(
            selector.TextSelectorConfig(
                type=selector.TextSelectorType.EMAIL
            )
        ),
        vol.Required("password"): selector.TextSelector(
            selector.TextSelectorConfig(
                type=selector.TextSelectorType.PASSWORD
            )
        ),
    }
    if include_notice:
        fields[vol.Required(ACKNOWLEDGE, default=False)] = bool
    return vol.Schema(fields)


def notice_schema():
    return vol.Schema({
        vol.Required(ACKNOWLEDGE, default=False): bool,
    })


def acknowledged_input(data):
    return data.get(ACKNOWLEDGE) is True


def credentials(data):
    return {
        "username": data["username"].strip(),
        "password": data["password"],
        "token_type": "id",
        NOTICE_KEY: NOTICE_VERSION,
    }


class ReactHealthConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1
    _notice_acknowledged = False

    async def _validate(self, data):
        if not data["username"].strip() or not data["password"]:
            return "invalid_auth"

        try:
            client = Client(data["username"], data["password"], "id")
            await self.hass.async_add_executor_job(client.authenticate)

        except AuthError:
            return "invalid_auth"

        except TransportError:
            return "cannot_connect"

        return None

    async def async_step_user(self, user_input=None):
        """Display the medical disclaimer before requesting credentials."""
        errors = {}

        if user_input is not None:
            self._notice_acknowledged = acknowledged_input(user_input)
            if self._notice_acknowledged:
                return await self.async_step_account()

            errors[ACKNOWLEDGE] = "medical_notice_required"

        return self.async_show_form(
            step_id="user",
            data_schema=notice_schema(),
            errors=errors,
        )

    async def async_step_account(self, user_input=None):
        """Configure an account only after explicit acknowledgment."""
        if not self._notice_acknowledged:
            return await self.async_step_user()

        errors = {}

        if user_input is not None:
            await self.async_set_unique_id(
                account_key(user_input["username"])
            )
            self._abort_if_unique_id_configured()

            error = await self._validate(user_input)

            if not error:
                return self.async_create_entry(
                    title="React Health",
                    data=credentials(user_input),
                )

            errors["base"] = error

        return self.async_show_form(
            step_id="account",
            data_schema=schema(),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        entry = self._get_reauth_entry()
        errors = {}

        if user_input is not None:
            if not acknowledged_input(user_input):
                errors[ACKNOWLEDGE] = "medical_notice_required"

            elif account_key(user_input["username"]) != entry.unique_id:
                errors["base"] = "wrong_account"

            else:
                error = await self._validate(user_input)

                if not error:
                    return self.async_update_reload_and_abort(
                        entry,
                        data_updates=credentials(user_input),
                    )

                errors["base"] = error

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=schema(include_notice=True),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return ReactHealthOptionsFlow()


class ReactHealthOptionsFlow(config_entries.OptionsFlowWithReload):

    async def async_step_init(self, user_input=None):
        errors = {}

        if user_input is not None:
            if acknowledged_input(user_input):
                return self.async_create_entry(
                    title="",
                    data={
                        **self.config_entry.options,
                        NOTICE_KEY: NOTICE_VERSION,
                    },
                )

            errors[ACKNOWLEDGE] = "medical_notice_required"

        return self.async_show_form(
            step_id="init",
            data_schema=notice_schema(),
            errors=errors,
        )
