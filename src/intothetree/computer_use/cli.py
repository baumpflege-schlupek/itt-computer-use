"""Command line."""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path
from typing import Annotated

import typer

from intothetree.computer_use.actions import Navigate
from intothetree.computer_use.config import (
    SCHEMA_PATH,
    ConfigError,
    load_tenant,
    missing_evidence,
    render_schema,
)
from intothetree.computer_use.environments.browser import BrowserSession
from intothetree.computer_use.evaluation.server import HOST, TestSite
from intothetree.computer_use.evaluation.tasks import (
    EvaluationTask,
    Outcome,
    check,
    download_dir,
    load_tasks,
    replay,
)
from intothetree.computer_use.policy import ApprovalRequest, HostAllowlist

app = typer.Typer(no_args_is_help=True, help="Aufgaben in einem isolierten Chrome erledigen.")


config_app = typer.Typer(no_args_is_help=True, help="Mandanten-Konfiguration.")
app.add_typer(config_app, name="config")


async def ask_in_terminal(request: ApprovalRequest) -> bool:
    question = f"Freigabe nötig: Daten senden an {request.url} ({request.method}). Erlauben?"
    return await asyncio.to_thread(typer.confirm, question, default=False)


async def _allow(_: ApprovalRequest) -> bool:
    return True


@config_app.command()
def validate(path: Annotated[Path, typer.Argument(help="tenant.yaml")]) -> None:
    """Mandanten-Konfiguration prüfen."""
    try:
        config = load_tenant(path)
    except ConfigError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    typer.echo(f"gültig: {config.tenant.id}, {config.model.model} in {config.model.location}")
    protection = config.data_protection
    typer.echo(f"Datenschutz: {_STATUS[protection.status]}")
    for item in protection.open_items:
        typer.echo(f"  offen: {item}")
    for path_ in missing_evidence(config, path):
        typer.echo(f"Warnung: Nachweis fehlt im Mandanten-Repo: {path_}", err=True)
    if config.browser.allowed_hosts and protection.status != "documented":
        typer.echo(
            "Warnung: echte Websites sind erlaubt, der DSGVO-konforme Einsatz ist aber nicht "
            "vollständig dokumentiert.",
            err=True,
        )


@config_app.command()
def schema(
    write: Annotated[
        bool, typer.Option("--write", help="Die Datei im Repo neu schreiben statt ausgeben")
    ] = False,
) -> None:
    """JSON Schema der tenant.yaml ausgeben."""
    if write:
        SCHEMA_PATH.write_text(render_schema(), encoding="utf-8")
        typer.echo(f"geschrieben: {SCHEMA_PATH}")
    else:
        typer.echo(render_schema(), nl=False)


_STATUS = {
    "not_documented": "nicht dokumentiert",
    "incomplete": "teilweise dokumentiert",
    "documented": "dokumentiert",
}


@app.command("tasks")
def list_tasks() -> None:
    """Testaufgaben anzeigen."""
    for task in load_tasks():
        typer.echo(f"{task.id:18} {task.goal}")


@app.command()
def demo(
    task_id: Annotated[str | None, typer.Argument(help="Kennung aus `tasks`")] = None,
    all_tasks: Annotated[bool, typer.Option("--all", help="Alle Testaufgaben")] = False,
    headless: Annotated[bool, typer.Option(help="Chrome nicht anzeigen")] = False,
    yes: Annotated[bool, typer.Option("--yes", help="Auf der Testseite alles freigeben")] = False,
) -> None:
    """Vorbereitete Schritte auf den Testseiten vorführen, ohne KI-Modell."""
    tasks = [task for task in load_tasks() if all_tasks or task.id == task_id]
    if not tasks:
        typer.echo("Bitte eine Kennung aus `computer-use tasks` oder --all angeben.", err=True)
        raise typer.Exit(2)
    failed = 0
    with tempfile.TemporaryDirectory() as directory:
        for task in tasks:
            typer.echo(f"\n{task.id}: {task.goal}")
            outcome, answer = asyncio.run(_demo(task, Path(directory), headless, yes))
            if answer:
                typer.echo(f"  Antwort: {answer}")
            result = "bestanden" if outcome.passed else f"NICHT bestanden: {outcome.problems}"
            typer.echo(f"  {result}")
            failed += not outcome.passed
    typer.echo(f"\n{len(tasks) - failed} von {len(tasks)} bestanden")
    if failed:
        raise typer.Exit(1)


async def _demo(
    task: EvaluationTask, base: Path, headless: bool, yes: bool
) -> tuple[Outcome, str | None]:
    with TestSite() as site:
        async with BrowserSession(
            HostAllowlist([HOST]),
            download_dir(base, task),
            approver=_allow if yes else ask_in_terminal,
            headless=headless,
            slow_mo_ms=0 if headless else 120,
        ) as session:
            await session.execute(Navigate(url=site.url + task.start))
            answer = await replay(task, session)
            if not headless:
                await asyncio.sleep(1.5)
            return check(task, answer, session, site), answer


if __name__ == "__main__":
    app()
