"""Tenant configuration: which model may be used, where it runs, and which sites are allowed."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path, PurePosixPath
from typing import Annotated, Literal

import yaml
from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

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


#: Generated from the models below; ``computer-use config schema --write`` rewrites it.
SCHEMA_PATH = Path(__file__).parent / "schema" / "tenant_config.schema.json"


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
    #: The enum only tells the schema what the check below enforces.
    location: Annotated[str, Field(json_schema_extra={"enum": sorted(EU_LOCATIONS)})]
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


class Evidence(_Model):
    """Evidence of GDPR-compliant use, e.g. a DPA: a copy in the tenant repo, a link, or both."""

    #: What the document is, e.g. ``processor_agreement``, ``dpia``, ``record_of_processing``.
    kind: Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*$")]
    title: str
    #: Relative to this tenant.yaml, inside the tenant repo.
    path: str | None = None
    #: Where the binding version is published, for terms that apply in their current version.
    url: AnyHttpUrl | None = None
    version: str | None = None
    #: When the business accepted or signed it, if that applies.
    accepted_on: date | None = None

    @field_validator("path")
    @classmethod
    def _relative(cls, value: str | None) -> str | None:
        if value is not None and PurePosixPath(value).is_absolute():
            raise ValueError("must be relative to tenant.yaml")
        return value

    @model_validator(mode="after")
    def _located(self) -> Evidence:
        if self.path is None and self.url is None:
            raise ValueError("needs a path, a url or both")
        return self


class DataProtection(_Model):
    """The tenant's own record of whether its use of the service is documented as GDPR-compliant.

    The service does not refuse to run on this. It reports the status, so that nobody has to
    guess, and warns where real sites are allowed but the use is not documented.
    """

    status: Literal["not_documented", "incomplete", "documented"] = "not_documented"
    evidence: list[Evidence] = []
    #: What is still missing, in the tenant's words.
    open_items: list[str] = []

    @model_validator(mode="after")
    def _consistent(self) -> DataProtection:
        if self.status == "documented" and (not self.evidence or self.open_items):
            raise ValueError("'documented' needs evidence and no open items")
        return self


class TenantConfig(_Model):
    schema_version: Literal[1]
    tenant: Tenant
    locale: str = "de"
    model: GeminiCloud
    browser: BrowserConfig = BrowserConfig()
    data_protection: DataProtection = DataProtection()


def render_schema() -> str:
    """JSON Schema of tenant.yaml, for editors and reviews. Rules that span several fields
    (evidence needs a path or a url, ``documented`` needs evidence) are only checked on load.
    """
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        **TenantConfig.model_json_schema(),
    }
    return json.dumps(schema, indent=2, ensure_ascii=False) + "\n"


def missing_evidence(config: TenantConfig, tenant_file: Path) -> list[str]:
    """Evidence paths that do not exist next to the given tenant.yaml."""
    base = tenant_file.parent
    paths = [e.path for e in config.data_protection.evidence if e.path is not None]
    return [p for p in paths if not (base / p).is_file()]


def load_tenant(path: Path) -> TenantConfig:
    try:
        return TenantConfig.model_validate(yaml.safe_load(path.read_text("utf-8")))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    except ValidationError as exc:
        # Without the input values: they do not belong in a terminal log.
        lines = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]
        raise ConfigError(f"{path}:\n" + "\n".join(lines)) from exc
