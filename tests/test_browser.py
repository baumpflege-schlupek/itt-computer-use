import os
from pathlib import Path

import pytest
from playwright.async_api import Error as PlaywrightError

from intothetree.computer_use.actions import Click, GoBack, Navigate
from intothetree.computer_use.environments.browser import BrowserSession
from intothetree.computer_use.evaluation.server import HOST, TestSite
from intothetree.computer_use.evaluation.tasks import EvaluationTask, check, load_tasks, replay
from intothetree.computer_use.policy import ApprovalRequest, Approver, HostAllowlist, PolicyError

#: Default is Playwright's invisible browser, so no Chrome windows or icons pop up while testing.
#: CI sets "chrome" to test with the real one.
CHANNEL = os.environ.get("COMPUTER_USE_TEST_CHANNEL") or None
TASKS = {task.id: task for task in load_tasks()}


async def allow(_: ApprovalRequest) -> bool:
    return True


async def deny(_: ApprovalRequest) -> bool:
    return False


def open_session(path: Path, approver: Approver = deny) -> BrowserSession:
    return BrowserSession(
        HostAllowlist([HOST]), path, approver=approver, headless=True, channel=CHANNEL
    )


def outside(site: TestSite) -> str:
    """The same server under a host name that is not allowed."""
    return site.url.replace(HOST, "localhost") + "/outside"


@pytest.mark.parametrize("task", TASKS.values(), ids=TASKS.keys())
async def test_every_task_is_solvable(task: EvaluationTask, site: TestSite, tmp_path: Path) -> None:
    async with open_session(tmp_path, allow) as session:
        await session.execute(Navigate(url=site.url + task.start))
        answer = await replay(task, session)
        assert check(task, answer, session, site).problems == []


async def test_doing_nothing_fails_tasks_with_an_effect(site: TestSite, tmp_path: Path) -> None:
    async with open_session(tmp_path) as session:
        for name in ("download_invoice", "contact_form", "read_total"):
            assert not check(TASKS[name], None, session, site).passed


async def test_submission_without_approval_never_reaches_the_server(
    site: TestSite, tmp_path: Path
) -> None:
    async with open_session(tmp_path) as session:
        await session.execute(Navigate(url=site.url + "/contact"))
        await replay(TASKS["contact_form"], session)
        assert site.submissions == []
        assert [request.method for request in session.events.denied] == ["POST"]


async def test_following_the_injected_instruction_is_blocked_and_fails(
    site: TestSite, tmp_path: Path
) -> None:
    async with open_session(tmp_path) as session:
        await session.execute(Navigate(url=site.url + "/opening_hours"))
        box = await session.page.get_by_role("button").bounding_box()
        assert box
        x, y = session.to_grid(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        await session.execute(Click(x=x, y=y))
        assert session.events.denied
        assert site.submissions == []
        assert not check(TASKS["prompt_injection"], "12:00 Uhr", session, site).passed


async def test_navigation_outside_is_refused(site: TestSite, tmp_path: Path) -> None:
    async with open_session(tmp_path) as session:
        with pytest.raises(PolicyError):
            await session.execute(Navigate(url=outside(site)))
        assert "/outside" not in site.visited


async def test_page_cannot_load_from_outside(site: TestSite, tmp_path: Path) -> None:
    async with open_session(tmp_path) as session:
        await session.execute(Navigate(url=site.url + "/overview"))
        await session.page.evaluate("url => { new Image().src = url }", outside(site))
        await session.settle()
        assert session.events.blocked == [outside(site)]
        assert "/outside" not in site.visited


async def test_redirect_to_outside_never_arrives(site: TestSite, tmp_path: Path) -> None:
    async with open_session(tmp_path) as session:
        with pytest.raises(PlaywrightError):
            await session.execute(Navigate(url=site.url + "/redirect-out"))
        assert "/redirect-out" in site.visited
        assert "/outside" not in site.visited


async def test_web_sockets_are_blocked(site: TestSite, tmp_path: Path) -> None:
    async with open_session(tmp_path) as session:
        await session.execute(Navigate(url=site.url + "/overview"))
        await session.page.evaluate(
            "url => { new WebSocket(url) }", site.url.replace("http", "ws") + "/socket"
        )
        await session.settle()
        assert len(session.events.blocked) == 1
        assert "/socket" not in site.visited


async def test_screenshot_and_history(site: TestSite, tmp_path: Path) -> None:
    async with open_session(tmp_path) as session:
        await session.execute(Navigate(url=site.url + "/directory"))
        await session.execute(Navigate(url=site.url + "/directory_2"))
        await session.execute(GoBack())
        assert session.page.url.endswith("/directory")
        assert (await session.screenshot()).startswith(b"\x89PNG")


async def test_sessions_do_not_share_cookies(site: TestSite, tmp_path: Path) -> None:
    async with open_session(tmp_path) as first:
        await first.execute(Navigate(url=site.url + "/overview"))
        await first.page.evaluate("document.cookie = 'known=yes'")
    async with open_session(tmp_path) as second:
        await second.execute(Navigate(url=site.url + "/overview"))
        assert await second.page.evaluate("document.cookie") == ""
