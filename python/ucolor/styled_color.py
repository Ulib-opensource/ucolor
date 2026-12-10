"""Immutable ANSI styling chain for :class:`UColor`."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import TYPE_CHECKING, TextIO

if TYPE_CHECKING:
    from .ucolor import UColor

from .color_mode import ColorMode, effective_mode

ESC = "\033["
RESET_SEQ = ESC + "0m"


@dataclass(frozen=True, slots=True)
class StyledColor:
    _fg: UColor
    _background: UColor | None
    _styles: tuple[int, ...] = ()

    def _with_style(self, code: int) -> StyledColor:
        if code in self._styles:
            return self
        return StyledColor(self._fg, self._background, self._styles + (code,))

    def bold(self) -> StyledColor:
        return self._with_style(1)

    def dim(self) -> StyledColor:
        return self._with_style(2)

    def italic(self) -> StyledColor:
        return self._with_style(3)

    def underline(self) -> StyledColor:
        return self._with_style(4)

    def blink(self) -> StyledColor:
        return self._with_style(5)

    def reverse(self) -> StyledColor:
        return self._with_style(7)

    def strikethrough(self) -> StyledColor:
        return self._with_style(9)

    def on(self, background: UColor | None) -> StyledColor:
        return StyledColor(self._fg, background, self._styles)

    def fg(self) -> str:
        return self._build_prefix()

    def bg(self) -> str:
        if self._background is None:
            return ""
        return self._background.bg()

    def wrap(self, text: str) -> str:
        if effective_mode() is ColorMode.NONE:
            return text
        return self._build_prefix() + text + RESET_SEQ

    def wrap_bg(self, text: str) -> str:
        if effective_mode() is ColorMode.NONE:
            return text
        if self._background is not None:
            return self._build_prefix() + text + RESET_SEQ
        return self._fg.wrap_bg(text)

    def wrapBg(self, text: str) -> str:
        return self.wrap_bg(text)

    def print(self, text: str) -> None:
        sys.stdout.write(self.wrap(text))

    def println(self, text: str) -> None:
        sys.stdout.write(self.wrap(text) + "\n")

    def printf(self, fmt: str, *args: object) -> None:
        sys.stdout.write(self.wrap(fmt % args))

    def print_to(self, out: TextIO, text: str) -> None:
        if out is None:
            raise TypeError("out must not be None")
        out.write(self.wrap(text))

    def printTo(self, out: TextIO, text: str) -> None:
        self.print_to(out, text)

    def _build_prefix(self) -> str:
        if effective_mode() is ColorMode.NONE:
            return ""
        parts = [f"{ESC}{code}m" for code in self._styles]
        rendered_foreground = self._fg
        if self._fg.alpha() != 1.0:
            if self._background is None or self._background.alpha() != 1.0:
                raise RuntimeError("A translucent foreground needs an explicit opaque background for terminal output")
            rendered_foreground = self._fg.composite_on(self._background)
        parts.append(rendered_foreground.fg())
        if self._background is not None:
            parts.append(self._background.bg())
        return "".join(parts)

    def __repr__(self) -> str:
        return f"StyledColor(fg={self._fg}, bg={self._background}, styles={list(self._styles)})"

    def toString(self) -> str:
        return self.__repr__()
