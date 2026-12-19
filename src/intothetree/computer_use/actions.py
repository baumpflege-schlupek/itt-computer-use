"""Normalised actions: what a model may ask the browser to do, independent of the provider.

Coordinates are a grid from 0 to 999 in both directions, relative to the screenshot.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

GRID = 1000
Coordinate = Annotated[int, Field(ge=0, lt=GRID)]


class _Action(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Click(_Action):
    kind: Literal["click"] = "click"
    x: Coordinate
    y: Coordinate
    button: Literal["left", "middle", "right"] = "left"
    count: Annotated[int, Field(ge=1, le=3)] = 1


class Move(_Action):
    kind: Literal["move"] = "move"
    x: Coordinate
    y: Coordinate


class Drag(_Action):
    kind: Literal["drag"] = "drag"
    x: Coordinate
    y: Coordinate
    to_x: Coordinate
    to_y: Coordinate


class Scroll(_Action):
    """Scroll at a position; distances are in pixels."""

    kind: Literal["scroll"] = "scroll"
    x: Coordinate = 500
    y: Coordinate = 500
    delta_x: int = 0
    delta_y: int = 0


class TypeText(_Action):
    """Type into the focused element."""

    kind: Literal["type_text"] = "type_text"
    text: str
    submit: bool = False


class PressKey(_Action):
    """A key or combination, e.g. ``Enter`` or ``Control+A``."""

    kind: Literal["press_key"] = "press_key"
    key: str


class Navigate(_Action):
    kind: Literal["navigate"] = "navigate"
    url: str


class GoBack(_Action):
    kind: Literal["go_back"] = "go_back"


class GoForward(_Action):
    kind: Literal["go_forward"] = "go_forward"


class Wait(_Action):
    kind: Literal["wait"] = "wait"
    seconds: Annotated[float, Field(gt=0, le=30)] = 1


Action = Annotated[
    Click | Move | Drag | Scroll | TypeText | PressKey | Navigate | GoBack | GoForward | Wait,
    Field(discriminator="kind"),
]
