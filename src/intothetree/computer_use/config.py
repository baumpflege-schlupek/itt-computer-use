"""Tenant configuration: which model may be used, where it runs, and which sites are allowed."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from intothetree.computer_use.policy import HostAllowlist, PolicyError

#: Where a model may process screenshots. Everything else is refused, above all ``global``, which
#: gives no residency guarantee. ``eu`` is Google's multi-region inside EU member states; single
#: regions are listed one by one because ``europe-*`` also contains London and Zurich.
EU_LOCATIONS = frozenset(
    {
        "eu",
        "europe-central2",
        "europe-north1",
        "europe-southwest1",
        "europe-west1",
        "europe-west3",
        "europe-west4",
        "europe-west8",
        "europe-west9",
    }
)


class ConfigError(Exception):
    """The tenant configuration is missing or invalid."""


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Tenant(_Model):
    id: Annotated[str, Field(pattern=r"^[a-z][a-z0-9-]*$")]
    name: str


class GeminiCloud(_Model):
    """Gemini on Google Cloud. Access uses Application Default Credentials, never a key."""

    provider: Literal["gemini_cloud"]
    #: Google Cloud project that runs and pays for the model. May belong to another tenant.
    project: str
    location: str
    model: str

    @field_validator("location")
    @classmethod
    def _inside_the_eu(cls, value: str) -> str:
        if value not in EU_LOCATIONS:
            raise ValueError(f"{value!r} is not an approved EU location")
        return value


class BrowserConfig(_Model):
    #: Exact host names tasks may use. Empty: only the built-in test pages.
    allowed_hosts: list[str] = []

    @field_validator("allowed_hosts")
    @classmethod
    def _plain_hosts(cls, value: list[str]) -> list[str]:
        if value:
            try:
                HostAllowlist(value)
            except PolicyError as exc:
                raise ValueError(str(exc)) from exc
        return value


class TenantConfig(_Model):
    schema_version: Literal[1]
    tenant: Tenant
    locale: str = "de"
    model: GeminiCloud
    browser: BrowserConfig = BrowserConfig()


def load_tenant(path: Path) -> TenantConfig:
    try:
        return TenantConfig.model_validate(yaml.safe_load(path.read_text("utf-8")))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    except ValidationError as exc:
        # Without the input values: they do not belong in a terminal log.
        lines = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]
        raise ConfigError(f"{path}:\n" + "\n".join(lines)) from exc
