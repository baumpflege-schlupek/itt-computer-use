import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from intothetree.computer_use.cli import app
from intothetree.computer_use.config import (
    EU_LOCATIONS,
    SCHEMA_PATH,
    ConfigError,
    load_tenant,
    missing_evidence,
    render_schema,
)

EXAMPLE = Path(__file__).parent.parent / "examples" / "tenant.yaml"


def test_example_is_valid() -> None:
    assert load_tenant(EXAMPLE).model.location == "eu"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("location: eu", "location: global"),
        ("location: eu", "location: us-central1"),
        ("location: eu", "location: europe-west2"),  # London
        ("location: eu", "location: europe-west6"),  # Zurich
        ("provider: gemini_cloud", "provider: claude"),
        ("www.example.com", '"*"'),
        ("locale: de", "api_key: abc"),
    ],
)
def test_refused(old: str, new: str, tmp_path: Path) -> None:
    text = EXAMPLE.read_text("utf-8")
    assert old in text
    path = tmp_path / "tenant.yaml"
    path.write_text(text.replace(old, new, 1), "utf-8")
    with pytest.raises(ConfigError):
        load_tenant(path)


PROTECTION = """
data_protection:
  status: {status}
  evidence:
    - kind: processor_agreement
      title: Auftragsverarbeitungsvertrag
      path: ../docs/dpa.pdf
      version: "2026-06-08"
      accepted_on: 2026-12-21
  open_items: {open_items}
"""


def _without_protection() -> str:
    text = EXAMPLE.read_text("utf-8")
    return text[: text.index("# Whether this business")]


def _tenant(tmp_path: Path, status: str = "incomplete", open_items: str = "[Caching]") -> Path:
    (tmp_path / "computer_use").mkdir()
    path = tmp_path / "computer_use" / "tenant.yaml"
    text = _without_protection() + PROTECTION.format(status=status, open_items=open_items)
    path.write_text(text, "utf-8")
    return path


def test_data_protection_defaults_to_not_documented(tmp_path: Path) -> None:
    path = tmp_path / "tenant.yaml"
    path.write_text(_without_protection(), "utf-8")
    assert load_tenant(path).data_protection.status == "not_documented"


def test_evidence_is_resolved_next_to_the_tenant_file(tmp_path: Path) -> None:
    path = _tenant(tmp_path)
    config = load_tenant(path)
    assert missing_evidence(config, path) == ["../docs/dpa.pdf"]
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "dpa.pdf").write_bytes(b"%PDF")
    assert missing_evidence(config, path) == []


@pytest.mark.parametrize(("status", "open_items"), [("documented", "[Caching]"), ("unknown", "[]")])
def test_inconsistent_status_is_refused(status: str, open_items: str, tmp_path: Path) -> None:
    with pytest.raises(ConfigError):
        load_tenant(_tenant(tmp_path, status, open_items))


def test_absolute_evidence_path_is_refused(tmp_path: Path) -> None:
    path = _tenant(tmp_path)
    path.write_text(path.read_text("utf-8").replace("../docs/dpa.pdf", "/etc/dpa.pdf"), "utf-8")
    with pytest.raises(ConfigError):
        load_tenant(path)


def test_validate_reports_but_does_not_refuse(tmp_path: Path) -> None:
    result = CliRunner().invoke(app, ["config", "validate", str(_tenant(tmp_path))])
    assert result.exit_code == 0
    assert "Datenschutz: teilweise dokumentiert" in result.output
    assert "offen: Caching" in result.output
    assert "Nachweis fehlt" in result.output
    assert "echte Websites sind erlaubt" in result.output


def test_evidence_needs_a_path_or_a_url(tmp_path: Path) -> None:
    path = _tenant(tmp_path)
    text = path.read_text("utf-8")
    linked = text.replace("path: ../docs/dpa.pdf", "url: https://example.com/dpa")
    path.write_text(linked, "utf-8")
    assert missing_evidence(load_tenant(path), path) == []
    path.write_text(text.replace("      path: ../docs/dpa.pdf\n", ""), "utf-8")
    with pytest.raises(ConfigError):
        load_tenant(path)


def test_committed_schema_is_current() -> None:
    assert SCHEMA_PATH.read_text(encoding="utf-8") == render_schema(), (
        "run `uv run computer-use config schema --write`"
    )


def test_schema_rejects_unknown_keys_in_every_object() -> None:
    schema = json.loads(render_schema())
    for name, definition in {**schema["$defs"], "root": schema}.items():
        if definition.get("type") == "object":
            assert definition["additionalProperties"] is False, name


def test_schema_lists_exactly_the_eu_locations() -> None:
    location = json.loads(render_schema())["$defs"]["GeminiCloud"]["properties"]["location"]
    assert set(location["enum"]) == EU_LOCATIONS


def test_schema_command_prints_the_committed_schema() -> None:
    result = CliRunner().invoke(app, ["config", "schema"])
    assert result.exit_code == 0
    assert result.output == SCHEMA_PATH.read_text(encoding="utf-8")
