"""The only module that reads the environment."""
from collections.abc import Mapping
from dataclasses import dataclass, field

from .errors import ConfigError


@dataclass(frozen=True)
class Settings:
    rates_url: str
    rates_token: str = field(repr=False)
    base_currency: str = "EUR"


def required(env: Mapping[str, str], name: str) -> str:
    value = env.get(name, "").strip()
    if not value:
        raise ConfigError(f"missing setting: {name}")
    return value


def load_settings(env: Mapping[str, str]) -> Settings:
    """Read all settings at the start of the app, so that a wrong value stops the start and not a request."""
    return Settings(
        rates_url=required(env, "RATES_URL"),
        rates_token=required(env, "RATES_TOKEN"),
        base_currency=env.get("BASE_CURRENCY", "EUR"),
    )
