"""Terminal color capability detection, matching the Java implementation."""

from __future__ import annotations

import os
import sys
from enum import Enum
from collections.abc import Mapping


class ColorMode(Enum):
    AUTO = "auto"
    TRUE_COLOR = "true_color"
    COLORS_256 = "colors_256"
    COLORS_16 = "colors_16"
    NONE = "none"


_forced_mode = ColorMode.AUTO


def force_mode(mode: ColorMode) -> None:
    global _forced_mode
    if not isinstance(mode, ColorMode):
        raise TypeError("mode must be a ColorMode")
    _forced_mode = mode


def forceMode(mode: ColorMode) -> None:
    force_mode(mode)


def effective_mode() -> ColorMode:
    if _forced_mode is not ColorMode.AUTO:
        return _forced_mode
    try:
        has_console = bool(sys.stdout.isatty())
    except (AttributeError, OSError):
        has_console = False
    return detect_mode(has_console, os.environ)


def effectiveMode() -> ColorMode:
    return effective_mode()


def detect_mode(has_console: bool, environment: Mapping[str, str | None]) -> ColorMode:
    if environment is None:
        raise TypeError("environment must not be None")

    no_color = environment.get("NO_COLOR")
    if no_color is not None and no_color != "":
        return ColorMode.NONE

    if "FORCE_COLOR" in environment:
        return _force_color_mode(environment.get("FORCE_COLOR"))

    if not has_console:
        return ColorMode.NONE
    term = environment.get("TERM")
    if term is not None and term.lower() == "dumb":
        return ColorMode.NONE

    color_term = environment.get("COLORTERM")
    if color_term is not None and color_term.lower() in ("truecolor", "24bit"):
        return ColorMode.TRUE_COLOR
    if term is not None and "256color" in term.lower():
        return ColorMode.COLORS_256
    return ColorMode.COLORS_16


def detectMode(has_console: bool, environment: Mapping[str, str | None]) -> ColorMode:
    return detect_mode(has_console, environment)


def _force_color_mode(value: str | None) -> ColorMode:
    if value is None:
        return ColorMode.TRUE_COLOR
    normalized = value.strip().lower()
    if normalized in ("0", "false", "off", "none", "never"):
        return ColorMode.NONE
    if normalized == "1":
        return ColorMode.COLORS_16
    if normalized == "2":
        return ColorMode.COLORS_256
    if normalized == "3":
        return ColorMode.TRUE_COLOR
    return ColorMode.TRUE_COLOR


def is_supported() -> bool:
    return effective_mode() is not ColorMode.NONE


def isSupported() -> bool:
    return is_supported()


def is_24bit_supported() -> bool:
    return effective_mode() is ColorMode.TRUE_COLOR


def is24BitSupported() -> bool:
    return is_24bit_supported()
