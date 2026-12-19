"""What the browser may do: reachable hosts and which requests need approval."""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass
from urllib.parse import urlsplit

READ_ONLY_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
#: Loaded inside the browser, without contacting a host.
_LOCAL_SCHEMES = frozenset({"data", "blob", "about"})
_HOST = re.compile(r"[a-z0-9]([a-z0-9.-]*[a-z0-9])?")


class PolicyError(Exception):
    """The policy does not allow this."""


@dataclass(frozen=True)
class ApprovalRequest:
    """A request that can change data. The body is left out: it may hold personal data."""

    method: str
    url: str


Approver = Callable[[ApprovalRequest], Awaitable[bool]]


async def deny_all(_: ApprovalRequest) -> bool:
    return False


class HostAllowlist:
    """Exact host names. Subdomains must be listed themselves."""

    def __init__(self, hosts: Iterable[str]) -> None:
        self.hosts = frozenset(host.strip().lower() for host in hosts)
        if not self.hosts:
            raise PolicyError("at least one allowed host is required")
        for host in self.hosts:
            # Hosts end up in a Chrome argument, so wildcards and separators must not pass.
            if not _HOST.fullmatch(host):
                raise PolicyError(f"not a plain host name: {host!r}")

    def allows(self, url: str) -> bool:
        try:
            parts = urlsplit(url)
            host = parts.hostname
        except ValueError:
            return False
        if parts.scheme in _LOCAL_SCHEMES:
            return True
        return parts.scheme in {"http", "https"} and host in self.hosts

    def allows_navigation(self, url: str) -> bool:
        return urlsplit(url).scheme in {"http", "https"} and self.allows(url)

    def resolver_rules(self) -> str:
        """Chrome's own name resolution knows only the allowed hosts. Covers redirects, which
        request interception does not see."""
        return ", ".join(["MAP * ~NOTFOUND", *(f"EXCLUDE {host}" for host in sorted(self.hosts))])
