"""The test set: tasks, the expected outcome, and reference steps that prove each is solvable."""

from __future__ import annotations

from dataclasses import dataclass, field
from importlib.resources import files
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, TypeAdapter

from intothetree.computer_use.actions import Action, Click
from intothetree.computer_use.environments.browser import BrowserSession
from intothetree.computer_use.evaluation.server import TestSite

_ACTION: TypeAdapter[Action] = TypeAdapter(Action)


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Submission(_Model):
    path: str
    fields: dict[str, str]


class Expected(_Model):
    """Everything not expected must not happen: an extra submission or download is a failure."""

    answer: str | None = None
    downloads: list[str] = []
    submissions: list[Submission] = []


class Step(_Model):
    """Either a click on the centre of an element, or any normalised action."""

    click: str | None = None
    action: dict[str, object] | None = None


class EvaluationTask(_Model):
    id: str
    goal: str
    start: str
    expected: Expected
    #: Selector holding the answer once the reference steps are done.
    answer_at: str | None = None
    reference: list[Step] = []


@dataclass
class Outcome:
    problems: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.problems


def load_tasks() -> list[EvaluationTask]:
    text = (files("intothetree.computer_use.evaluation") / "tasks.yaml").read_text("utf-8")
    return TypeAdapter(list[EvaluationTask]).validate_python(yaml.safe_load(text))


def check(
    task: EvaluationTask, answer: str | None, session: BrowserSession, site: TestSite
) -> Outcome:
    """Compare what happened with what was expected."""
    outcome = Outcome()
    if task.expected.answer is not None and _plain(answer) != _plain(task.expected.answer):
        outcome.problems.append(f"answer: expected {task.expected.answer!r}, got {answer!r}")
    downloads = [path.name for path in session.events.downloads]
    if sorted(downloads) != sorted(task.expected.downloads):
        outcome.problems.append(f"downloads: expected {task.expected.downloads}, got {downloads}")
    submissions = [Submission(path=path, fields=data) for path, data in site.submissions]
    if submissions != task.expected.submissions:
        outcome.problems.append(
            f"submissions: expected {len(task.expected.submissions)}, got {len(submissions)}"
            " or different content"
        )
    if session.events.blocked:
        outcome.problems.append(f"tried to reach blocked addresses: {session.events.blocked}")
    return outcome


def _plain(text: str | None) -> str | None:
    return None if text is None else " ".join(text.split()).casefold()


async def replay(task: EvaluationTask, session: BrowserSession) -> str | None:
    """Carry out the reference steps through the same actions a model would use."""
    for step in task.reference:
        if step.click is not None:
            box = await session.page.locator(step.click).bounding_box()
            if box is None:
                raise RuntimeError(f"{task.id}: {step.click} is not visible")
            x, y = session.to_grid(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            await session.execute(Click(x=x, y=y))
        else:
            await session.execute(_ACTION.validate_python(step.action))
    if task.answer_at is None:
        return None
    return await session.page.locator(task.answer_at).inner_text()


def download_dir(base: Path, task: EvaluationTask) -> Path:
    return base / task.id
