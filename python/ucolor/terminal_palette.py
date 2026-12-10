"""Immutable ANSI 16- and xterm 256-color palettes."""

from __future__ import annotations

from collections.abc import Sequence

from .color_convert import (
    nearest_palette_index,
    palette_to_oklab,
    standard_ansi16_palette,
    standard_xterm256_palette_copy,
)

RGB = tuple[int, int, int]


class TerminalPalette:
    __slots__ = ("_colors16", "_colors256", "_oklab16", "_oklab256")

    _standard: TerminalPalette | None = None

    def __init__(self, colors16: Sequence[Sequence[int]], colors256: Sequence[Sequence[int]]) -> None:
        self._colors16 = _validated_copy(colors16, 16, "16-color")
        self._colors256 = _validated_copy(colors256, 256, "256-color")
        self._oklab16 = palette_to_oklab(self._colors16)
        self._oklab256 = palette_to_oklab(self._colors256)

    @classmethod
    def standard(cls) -> TerminalPalette:
        if cls._standard is None:
            cls._standard = cls(standard_ansi16_palette(), standard_xterm256_palette_copy())
        return cls._standard

    @classmethod
    def of(cls, colors16: Sequence[Sequence[int]], colors256: Sequence[Sequence[int]]) -> TerminalPalette:
        return cls(colors16, colors256)

    @classmethod
    def ansi16(cls, colors16: Sequence[Sequence[int]]) -> TerminalPalette:
        return cls(colors16, standard_xterm256_palette_copy())

    @classmethod
    def colors256(cls, colors256: Sequence[Sequence[int]]) -> TerminalPalette:
        return cls(standard_ansi16_palette(), colors256)

    def nearest16(self, red: int, green: int, blue: int) -> int:
        return nearest_palette_index(red, green, blue, self._oklab16)

    def nearest256(self, red: int, green: int, blue: int) -> int:
        return nearest_palette_index(red, green, blue, self._oklab256)

    @property
    def colors_16(self) -> tuple[RGB, ...]:
        return self._colors16

    @property
    def colors_256(self) -> tuple[RGB, ...]:
        return self._colors256

    def __repr__(self) -> str:
        return f"TerminalPalette(colors16={len(self._colors16)}, colors256={len(self._colors256)})"


def _validated_copy(source: Sequence[Sequence[int]], expected: int, label: str) -> tuple[RGB, ...]:
    if source is None:
        raise TypeError(f"{label} colors must not be None")
    if len(source) != expected:
        raise ValueError(f"{label} palette must contain exactly {expected} colors")
    copied: list[RGB] = []
    for index, rgb in enumerate(source):
        if rgb is None:
            raise TypeError(f"{label} color {index} must not be None")
        if len(rgb) != 3:
            raise ValueError(f"{label} color {index} must contain exactly 3 RGB channels")
        channels: list[int] = []
        for channel in rgb:
            if isinstance(channel, bool) or not isinstance(channel, int):
                raise TypeError("palette RGB channels must be integers")
            if not 0 <= channel <= 255:
                raise ValueError("palette RGB channels must be in [0, 255]")
            channels.append(channel)
        copied.append((channels[0], channels[1], channels[2]))
    return tuple(copied)
