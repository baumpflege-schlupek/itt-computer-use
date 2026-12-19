from pathlib import Path

import pytest

from intothetree.computer_use.config import ConfigError, load_tenant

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
