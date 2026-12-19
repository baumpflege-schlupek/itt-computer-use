import pytest

from intothetree.computer_use.policy import HostAllowlist, PolicyError


@pytest.mark.parametrize(
    ("url", "allowed"),
    [
        ("https://example.com/a", True),
        ("https://EXAMPLE.com:8443/a", True),
        ("https://sub.example.com/", False),
        ("https://example.com.evil.test/", False),
        ("https://example.com@evil.test/", False),
        ("https://evil.test/?example.com", False),
        ("file:///etc/passwd", False),
        ("javascript:alert(1)", False),
        ("http://[broken", False),
    ],
)
def test_allowlist(url: str, allowed: bool) -> None:
    assert HostAllowlist(["example.com"]).allows(url) is allowed


def test_local_schemes_load_but_are_no_navigation_target() -> None:
    allowlist = HostAllowlist(["example.com"])
    assert allowlist.allows("data:image/png;base64,AA==")
    assert not allowlist.allows_navigation("data:text/html,hello")


@pytest.mark.parametrize("hosts", [[], [""], ["*"], ["*.example.com"], ["a.test, MAP * b.test"]])
def test_unsafe_hosts_are_rejected(hosts: list[str]) -> None:
    with pytest.raises(PolicyError):
        HostAllowlist(hosts)
