"""Parser for UColor's supported static CSS Color 4 color values."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable

from .color_convert import (
    a98_rgb_to_xyz_d65,
    clamp,
    display_p3_to_xyz,
    gamma_decode,
    lab_to_xyz_d65,
    linear_display_p3_to_xyz,
    linear_srgb_to_xyz,
    lch_to_xyz_d65,
    oklab_to_xyz_d65,
    oklch_to_xyz_d65,
    prophoto_rgb_to_xyz_d65,
    rec2020_rgb_to_xyz_d65,
    srgb_to_xyz,
    xyz_d50_to_d65,
)

if TYPE_CHECKING:
    from .ucolor import UColor


def parse(input_value: str) -> UColor:
    if input_value is None:
        raise TypeError("color must not be None")
    value = input_value.strip()
    if not value:
        raise ValueError("CSS color cannot be empty")
    from .ucolor import UColor

    if value.startswith("#"):
        return UColor.hex(value)
    open_index = value.find("(")
    if open_index > 0 and value.endswith(")"):
        function = value[:open_index].strip().lower()
        body = value[open_index + 1:-1].strip()
        parsers: dict[str, Callable[[type[UColor], str], UColor]] = {
            "rgb": _parse_rgb,
            "rgba": _parse_rgb,
            "hsl": _parse_hsl,
            "hsla": _parse_hsl,
            "hwb": _parse_hwb,
            "lab": _parse_lab,
            "lch": _parse_lch,
            "oklab": _parse_oklab,
            "oklch": _parse_oklch,
            "color": _parse_color,
        }
        parser = parsers.get(function)
        if parser is None:
            raise ValueError(f"Unsupported CSS color function: {function}")
        return parser(UColor, body)
    normalized = value.lower()
    if normalized == "transparent":
        return UColor.rgba(0, 0, 0, 0)
    from .css_colors import get
    red, green, blue = get(normalized)
    return UColor.rgb(red, green, blue)


def _parse_rgb(color_type: type[UColor], body: str) -> UColor:
    args = _arguments(body, 3)
    red, green, blue = (_rgb_channel(_parse_number(value)) for value in args.channels)
    return color_type.srgb(red, green, blue, _alpha(args.alpha))


def _parse_hsl(color_type: type[UColor], body: str) -> UColor:
    args = _arguments(body, 3)
    from .color_convert import hsl_to_srgb
    hue = _parse_angle(args.channels[0])
    saturation = _parse_number(args.channels[1]).value
    lightness = _parse_number(args.channels[2]).value
    return color_type.srgb(*hsl_to_srgb(hue, saturation, lightness), _alpha(args.alpha))


def _parse_hwb(color_type: type[UColor], body: str) -> UColor:
    args = _arguments(body, 3)
    hue = _parse_angle(args.channels[0])
    white = clamp(_parse_number(args.channels[1]).value / 100.0, 0.0, 1.0)
    black = clamp(_parse_number(args.channels[2]).value / 100.0, 0.0, 1.0)
    total = white + black
    if total >= 1.0:
        gray = white / total
        return color_type.srgb(gray, gray, gray, _alpha(args.alpha))
    from .color_convert import hsl_to_srgb
    pure = hsl_to_srgb(hue, 100.0, 50.0)
    scale = 1.0 - total
    red, green, blue = (channel * scale + white for channel in pure)
    return color_type.srgb(red, green, blue, _alpha(args.alpha))


def _parse_oklab(color_type: type[UColor], body: str) -> UColor:
    args = _arguments(body, 3)
    lightness = _normalized_lightness(_parse_number(args.channels[0]))
    axis_a = _ok_axis(_parse_number(args.channels[1]))
    axis_b = _ok_axis(_parse_number(args.channels[2]))
    return color_type._from_xyz_d65(*oklab_to_xyz_d65(lightness, axis_a, axis_b), alpha=_alpha(args.alpha))


def _parse_oklch(color_type: type[UColor], body: str) -> UColor:
    args = _arguments(body, 3)
    lightness = _normalized_lightness(_parse_number(args.channels[0]))
    chroma_number = _parse_number(args.channels[1])
    chroma = chroma_number.value * 0.004 if chroma_number.percent else chroma_number.value
    hue = _parse_angle(args.channels[2])
    return color_type._from_xyz_d65(*oklch_to_xyz_d65(lightness, chroma, hue), alpha=_alpha(args.alpha))


def _parse_lab(color_type: type[UColor], body: str) -> UColor:
    args = _arguments(body, 3)
    lightness = _parse_number(args.channels[0]).value
    a_value, b_value = _parse_number(args.channels[1]), _parse_number(args.channels[2])
    axis_a = a_value.value * 1.25 if a_value.percent else a_value.value
    axis_b = b_value.value * 1.25 if b_value.percent else b_value.value
    return color_type._from_xyz_d65(*lab_to_xyz_d65(lightness, axis_a, axis_b), alpha=_alpha(args.alpha))


def _parse_lch(color_type: type[UColor], body: str) -> UColor:
    args = _arguments(body, 3)
    lightness = _parse_number(args.channels[0]).value
    chroma_value = _parse_number(args.channels[1])
    chroma = chroma_value.value * 1.5 if chroma_value.percent else chroma_value.value
    hue = _parse_angle(args.channels[2])
    return color_type._from_xyz_d65(*lch_to_xyz_d65(lightness, chroma, hue), alpha=_alpha(args.alpha))


def _parse_color(color_type: type[UColor], body: str) -> UColor:
    parsed = _profile_arguments(body)
    values = tuple(_normalized_channel(_parse_number(token)) for token in parsed.channels)
    red, green, blue = values
    profile = parsed.profile
    if profile == "srgb":
        xyz = srgb_to_xyz(red, green, blue)
    elif profile == "srgb-linear":
        xyz = linear_srgb_to_xyz(red, green, blue)
    elif profile == "display-p3":
        xyz = display_p3_to_xyz(red, green, blue)
    elif profile == "a98-rgb":
        xyz = a98_rgb_to_xyz_d65(red, green, blue)
    elif profile == "rec2020":
        xyz = rec2020_rgb_to_xyz_d65(red, green, blue)
    elif profile == "prophoto-rgb":
        xyz = prophoto_rgb_to_xyz_d65(red, green, blue)
    elif profile in ("xyz", "xyz-d65"):
        xyz = (red, green, blue)
    elif profile == "xyz-d50":
        xyz = xyz_d50_to_d65(red, green, blue)
    else:
        raise ValueError(f"Unsupported CSS color() profile: {profile}")
    return color_type._from_xyz_d65(*xyz, alpha=_alpha(parsed.alpha))


@dataclass(frozen=True, slots=True)
class _Number:
    value: float
    percent: bool = False


@dataclass(frozen=True, slots=True)
class _Arguments:
    channels: tuple[str, ...]
    alpha: str | None


@dataclass(frozen=True, slots=True)
class _ProfileArguments:
    profile: str
    channels: tuple[str, ...]
    alpha: str | None


def _arguments(body: str, channel_count: int) -> _Arguments:
    slash = body.split("/")
    if len(slash) > 2:
        raise ValueError("CSS color has more than one alpha separator")
    channels = _tokens(slash[0])
    alpha = _single_token(slash[1], "alpha") if len(slash) == 2 else None
    if alpha is None and len(channels) == channel_count + 1:
        alpha, channels = channels[channel_count], channels[:channel_count]
    if len(channels) != channel_count:
        raise ValueError(f"Expected {channel_count} CSS color channels")
    return _Arguments(tuple(channels), alpha)


def _profile_arguments(body: str) -> _ProfileArguments:
    slash = body.split("/")
    if len(slash) > 2:
        raise ValueError("CSS color has more than one alpha separator")
    values = _tokens(slash[0])
    if not values:
        raise ValueError("CSS color() requires a profile name")
    profile = values[0].lower()
    channels = values[1:]
    alpha = _single_token(slash[1], "alpha") if len(slash) == 2 else None
    if alpha is None and len(channels) == 4:
        alpha, channels = channels[3], channels[:3]
    if len(channels) != 3:
        raise ValueError("color() requires a profile and three channels")
    return _ProfileArguments(profile, tuple(channels), alpha)


def _tokens(value: str) -> list[str]:
    value = value.strip()
    return re.split(r"[,\s]+", value) if value else []


def _single_token(value: str, label: str) -> str:
    tokens = _tokens(value)
    if len(tokens) != 1:
        raise ValueError(f"Expected one {label} value")
    return tokens[0]


def _parse_number(token: str) -> _Number:
    value = token.strip().lower()
    if value == "none":
        return _Number(0.0)
    percent = value.endswith("%")
    number = value[:-1] if percent else value
    try:
        parsed = float(number)
    except ValueError as exc:
        raise ValueError(f"Invalid CSS color number: {token}") from exc
    if not math.isfinite(parsed):
        raise ValueError(f"CSS color channel must be finite: {token}")
    return _Number(parsed, percent)


def _parse_angle(token: str) -> float:
    value = token.strip().lower()
    for unit, multiplier in (("deg", 1.0), ("grad", 0.9), ("rad", 180.0 / math.pi), ("turn", 360.0)):
        if value.endswith(unit):
            return _parse_numeric(value[:-len(unit)]) * multiplier
    angle = _parse_number(value)
    if angle.percent:
        raise ValueError("Hue angles cannot be percentages")
    return angle.value


def _parse_numeric(value: str) -> float:
    try:
        parsed = float(value.strip())
    except ValueError as exc:
        raise ValueError(f"Invalid CSS angle: {value}") from exc
    if not math.isfinite(parsed):
        raise ValueError("CSS angle must be finite")
    return parsed


def _normalized_lightness(value: _Number) -> float:
    return value.value / 100.0 if value.percent else value.value


def _ok_axis(value: _Number) -> float:
    return value.value * 0.004 if value.percent else value.value


def _normalized_channel(value: _Number) -> float:
    return value.value / 100.0 if value.percent else value.value


def _rgb_channel(value: _Number) -> float:
    normalized = value.value / 100.0 if value.percent else value.value / 255.0
    return clamp(normalized, 0.0, 1.0)


def _alpha(token: str | None) -> float:
    if token is None:
        return 1.0
    value = _parse_number(token)
    return clamp(value.value / 100.0 if value.percent else value.value, 0.0, 1.0)
