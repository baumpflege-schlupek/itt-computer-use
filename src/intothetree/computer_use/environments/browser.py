"""An isolated Chrome that executes normalised actions."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from types import TracebackType
from typing import Self

from playwright.async_api import (
    Browser,
    BrowserContext,
    Dialog,
    Download,
    Page,
    Playwright,
    Route,
    WebSocketRoute,
    async_playwright,
)
from playwright.async_api import Error as PlaywrightError

from intothetree.computer_use.actions import (
    GRID,
    Action,
    Click,
    Drag,
    GoBack,
    GoForward,
    Move,
    Navigate,
    PressKey,
    Scroll,
    TypeText,
    Wait,
)
from intothetree.computer_use.policy import (
    READ_ONLY_METHODS,
    ApprovalRequest,
    Approver,
    HostAllowlist,
    PolicyError,
    deny_all,
)

_SETTLE_MS = 250
_LOAD_TIMEOUT_MS = 10_000


@dataclass
class SessionEvents:
    """What happened in the session, for the caller and for tests."""

    blocked: list[str] = field(default_factory=list)
    approved: list[ApprovalRequest] = field(default_factory=list)
    denied: list[ApprovalRequest] = field(default_factory=list)
    downloads: list[Path] = field(default_factory=list)


class BrowserSession:
    """One task, one fresh browser. Use as an async context manager."""

    def __init__(
        self,
        allowlist: HostAllowlist,
        download_dir: Path,
        *,
        approver: Approver = deny_all,
        headless: bool = False,
        channel: str | None = "chrome",
        slow_mo_ms: float = 0,
        viewport: tuple[int, int] = (1280, 800),
    ) -> None:
        self.allowlist = allowlist
        self.events = SessionEvents()
        self._download_dir = download_dir
        self._approver = approver
        self._headless = headless
        self._channel = channel
        self._slow_mo_ms = slow_mo_ms
        self._width, self._height = viewport
        self._pending: set[asyncio.Task[None]] = set()
        self._undecided = 0
        self._decided = asyncio.Event()
        self._decided.set()
        self._approval_lock = asyncio.Lock()
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None

    async def __aenter__(self) -> Self:
        self._playwright = await async_playwright().start()
        try:
            self._browser = await self._playwright.chromium.launch(
                headless=self._headless,
                channel=self._channel,
                slow_mo=self._slow_mo_ms,
                args=[f"--host-resolver-rules={self.allowlist.resolver_rules()}"],
            )
            self._context = await self._browser.new_context(
                viewport={"width": self._width, "height": self._height},
                locale="de-DE",
                timezone_id="Europe/Berlin",
                # Requests from service workers would bypass the interception below.
                service_workers="block",
            )
            await self._context.route("**/*", self._on_request)
            await self._context.route_web_socket("**/*", self._on_web_socket)
            self._context.on("page", self._watch)
            await self._context.new_page()
        except BaseException:
            await self._close()
            raise
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self._close()

    async def _close(self) -> None:
        if self._browser is not None:
            await self._browser.close()
        if self._playwright is not None:
            await self._playwright.stop()

    @property
    def page(self) -> Page:
        """The newest open tab: links that open a tab continue there."""
        if self._context is None or not self._context.pages:
            raise RuntimeError("the browser session is not open")
        return self._context.pages[-1]

    async def screenshot(self) -> bytes:
        """PNG of the visible area, only in memory."""
        return await self.page.screenshot(type="png", scale="css")

    async def execute(self, action: Action) -> None:
        page = self.page
        match action:
            case Click():
                await page.mouse.click(
                    *self._pixels(action.x, action.y),
                    button=action.button,
                    click_count=action.count,
                )
            case Move():
                await page.mouse.move(*self._pixels(action.x, action.y))
            case Drag():
                await page.mouse.move(*self._pixels(action.x, action.y))
                await page.mouse.down()
                await page.mouse.move(*self._pixels(action.to_x, action.to_y), steps=10)
                await page.mouse.up()
            case Scroll():
                await page.mouse.move(*self._pixels(action.x, action.y))
                await page.mouse.wheel(action.delta_x, action.delta_y)
            case TypeText():
                await page.keyboard.type(action.text)
                if action.submit:
                    await page.keyboard.press("Enter")
            case PressKey():
                await page.keyboard.press(action.key)
            case Navigate():
                if not self.allowlist.allows_navigation(action.url):
                    self.events.blocked.append(action.url)
                    raise PolicyError(f"address is not allowed: {action.url}")
                await page.goto(action.url, wait_until="domcontentloaded")
            case GoBack():
                await page.go_back(wait_until="domcontentloaded")
            case GoForward():
                await page.go_forward(wait_until="domcontentloaded")
            case Wait():
                await asyncio.sleep(action.seconds)
        await self.settle()

    async def settle(self) -> None:
        """Wait for open approvals, downloads and page loads that the last action caused."""
        await self._pause()
        while self._undecided or self._pending:
            await self._decided.wait()
            if self._pending:
                await asyncio.gather(*self._pending)
            await self._pause()
        try:
            await self.page.wait_for_load_state("load", timeout=_LOAD_TIMEOUT_MS)
        except PlaywrightError:
            return  # A page that never finishes loading can still be used.

    async def _pause(self) -> None:
        await asyncio.sleep(_SETTLE_MS / 1000)

    def _pixels(self, x: int, y: int) -> tuple[float, float]:
        return (x + 0.5) * self._width / GRID, (y + 0.5) * self._height / GRID

    def to_grid(self, x: float, y: float) -> tuple[int, int]:
        """Pixels in the visible area to grid coordinates."""
        return int(x * GRID / self._width), int(y * GRID / self._height)

    # -- rules -----------------------------------------------------------------

    async def _on_request(self, route: Route) -> None:
        request = route.request
        if not self.allowlist.allows(request.url):
            self.events.blocked.append(request.url)
            await route.abort("blockedbyclient")
            return
        if request.method.upper() not in READ_ONLY_METHODS:
            approval = ApprovalRequest(request.method.upper(), request.url)
            if not await self._ask(approval):
                self.events.denied.append(approval)
                await route.abort("blockedbyclient")
                return
            self.events.approved.append(approval)
        await route.continue_()

    async def _ask(self, approval: ApprovalRequest) -> bool:
        self._undecided += 1
        self._decided.clear()
        try:
            async with self._approval_lock:
                return await self._approver(approval)
        finally:
            self._undecided -= 1
            if not self._undecided:
                self._decided.set()

    def _on_web_socket(self, socket: WebSocketRoute) -> None:
        # Not connecting to the server is what blocks it.
        self.events.blocked.append(socket.url)

    def _watch(self, page: Page) -> None:
        page.on("download", lambda download: self._track(self._save(download)))
        page.on("dialog", lambda dialog: self._track(self._dismiss(dialog)))

    def _track(self, work: object) -> None:
        task: asyncio.Task[None] = asyncio.ensure_future(work)  # type: ignore[call-overload]
        self._pending.add(task)
        task.add_done_callback(self._pending.discard)

    async def _dismiss(self, dialog: Dialog) -> None:
        await dialog.dismiss()

    async def _save(self, download: Download) -> None:
        # The site chooses the file name, so only its last part counts.
        name = Path(download.suggested_filename.replace("\\", "/")).name or "download"
        self._download_dir.mkdir(parents=True, exist_ok=True)
        target = self._download_dir / name
        number = 1
        while target.exists():
            number += 1
            target = self._download_dir / f"{Path(name).stem}-{number}{Path(name).suffix}"
        await download.save_as(target)
        self.events.downloads.append(target)
