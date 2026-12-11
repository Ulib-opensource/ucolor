"""Immutable, double-precision color values and terminal styling."""

from __future__ import annotations

import math
import sys
from collections.abc import Iterable
from typing import TextIO, cast

from . import color_convert as convert
from .color_mode import ColorMode, effective_mode, force_mode as _force_mode, is_24bit_supported as _is_24bit_supported, is_supported as _is_supported
from .color_spaces import ColorSpace, ICCProfile
from .terminal_palette import TerminalPalette
from . import terminal_text
from .styled_color import StyledColor


_terminal_palette = TerminalPalette.standard()


class UColor:
    """Immutable color stored as linear-light XYZ D65 plus normalized alpha.

    The primary method names match the Java UColor API. Snake-case aliases are
    also provided for Python callers.
    """

    __slots__ = ("_x", "_y", "_z", "_alpha", "_r", "_g", "_b", "_a")

    _x: float
    _y: float
    _z: float
    _alpha: float
    _r: int
    _g: int
    _b: int
    _a: int

    def __init__(self, x: float, y: float, z: float, alpha: float = 1.0) -> None:
        for name, value in (("XYZ D65 X", x), ("XYZ D65 Y", y), ("XYZ D65 Z", z), ("Alpha", alpha)):
            convert.require_finite(name, value)
        alpha = convert.clamp(alpha, 0.0, 1.0)
        red, green, blue = convert.xyz_d65_to_rgb(x, y, z)
        object.__setattr__(self, "_x", float(x))
        object.__setattr__(self, "_y", float(y))
        object.__setattr__(self, "_z", float(z))
        object.__setattr__(self, "_alpha", alpha)
        object.__setattr__(self, "_r", red)
        object.__setattr__(self, "_g", green)
        object.__setattr__(self, "_b", blue)
        object.__setattr__(self, "_a", int(math.floor(alpha * 255.0 + 0.5)))

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("UColor values are immutable")

    @classmethod
    def _from_xyz_d65(cls, x: float, y: float, z: float, alpha: float = 1.0) -> UColor:
        return cls(x, y, z, alpha)

    @classmethod
    def rgb(cls, red: int, green: int, blue: int) -> UColor:
        return cls.rgba(red, green, blue, 255)

    @classmethod
    def rgba(cls, red: int, green: int, blue: int, alpha: int) -> UColor:
        red, green, blue, alpha = (_clamp_byte(value) for value in (red, green, blue, alpha))
        return cls._from_xyz_d65(*convert.srgb_to_xyz(red / 255.0, green / 255.0, blue / 255.0), alpha / 255.0)

    @classmethod
    def hex(cls, hex_value: str) -> UColor:
        if hex_value is None:
            raise TypeError("hex must not be None")
        value = hex_value[1:] if hex_value.startswith("#") else hex_value
        if len(value) in (3, 4):
            value = "".join(character * 2 for character in value)
        if len(value) == 6:
            value += "FF"
        if len(value) != 8 or any(character not in "0123456789abcdefABCDEF" for character in value):
            raise ValueError(f"Invalid hex color: {hex_value}")
        red, green, blue, alpha = (int(value[index:index + 2], 16) for index in range(0, 8, 2))
        return cls.rgba(red, green, blue, alpha)

    @classmethod
    def css(cls, value: str) -> UColor:
        from .css_color_parser import parse
        return parse(value)

    @classmethod
    def hsl(cls, hue: float, saturation: float, lightness: float) -> UColor:
        return cls.hsla(hue, saturation, lightness, 1.0)

    @classmethod
    def hsla(cls, hue: float, saturation: float, lightness: float, alpha: float) -> UColor:
        return cls.srgb(*convert.hsl_to_srgb(hue, saturation, lightness), alpha)

    @classmethod
    def srgb(cls, red: float, green: float, blue: float, alpha: float = 1.0) -> UColor:
        return cls._from_xyz_d65(*convert.srgb_to_xyz(red, green, blue), alpha)

    @classmethod
    def linear_srgb(cls, red: float, green: float, blue: float, alpha: float = 1.0) -> UColor:
        for label, value in (("Linear sRGB red", red), ("Linear sRGB green", green), ("Linear sRGB blue", blue)):
            convert.require_finite(label, value)
        return cls._from_xyz_d65(*convert.linear_srgb_to_xyz(red, green, blue), alpha)

    @classmethod
    def linearSrgb(cls, red: float, green: float, blue: float, alpha: float = 1.0) -> UColor:
        return cls.linear_srgb(red, green, blue, alpha)

    @classmethod
    def hwb(cls, hue: float, whiteness: float, blackness: float) -> UColor:
        return cls.hwba(hue, whiteness, blackness, 1.0)

    @classmethod
    def hwba(cls, hue: float, whiteness: float, blackness: float, alpha: float) -> UColor:
        for label, value in (("Hue", hue), ("Whiteness", whiteness), ("Blackness", blackness)):
            convert.require_finite(label, value)
        white = convert.clamp(whiteness, 0.0, 100.0) / 100.0
        black = convert.clamp(blackness, 0.0, 100.0) / 100.0
        total = white + black
        if total >= 1.0:
            gray = white / total
            return cls.srgb(gray, gray, gray, alpha)
        pure = convert.hsl_to_srgb(hue, 100.0, 50.0)
        scale = 1.0 - total
        red, green, blue = (channel * scale + white for channel in pure)
        return cls.srgb(red, green, blue, alpha)

    @classmethod
    def oklab(cls, lightness: float, a: float, b: float) -> UColor:
        return cls._from_xyz_d65(*convert.oklab_to_xyz_d65(lightness, a, b))

    @classmethod
    def oklch(cls, lightness: float, chroma: float, hue: float) -> UColor:
        return cls._from_xyz_d65(*convert.oklch_to_xyz_d65(lightness, chroma, hue))

    @classmethod
    def oklcha(cls, lightness: float, chroma: float, hue: float, alpha: float) -> UColor:
        return cls._from_xyz_d65(*convert.oklch_to_xyz_d65(lightness, chroma, hue), alpha)

    @classmethod
    def oklaba(cls, lightness: float, a: float, b: float, alpha: float) -> UColor:
        return cls._from_xyz_d65(*convert.oklab_to_xyz_d65(lightness, a, b), alpha)

    @classmethod
    def lab(cls, lightness: float, a: float, b: float) -> UColor:
        return cls._from_xyz_d65(*convert.lab_to_xyz_d65(lightness, a, b))

    @classmethod
    def laba(cls, lightness: float, a: float, b: float, alpha: float) -> UColor:
        return cls._from_xyz_d65(*convert.lab_to_xyz_d65(lightness, a, b), alpha)

    @classmethod
    def lch(cls, lightness: float, chroma: float, hue: float) -> UColor:
        return cls._from_xyz_d65(*convert.lch_to_xyz_d65(lightness, chroma, hue))

    @classmethod
    def lcha(cls, lightness: float, chroma: float, hue: float, alpha: float) -> UColor:
        return cls._from_xyz_d65(*convert.lch_to_xyz_d65(lightness, chroma, hue), alpha)

    @classmethod
    def cmyk(cls, cyan: float, magenta: float, yellow: float, key: float, profile: ICCProfile | None = None) -> UColor:
        if profile is not None:
            if not isinstance(profile, ICCProfile):
                raise TypeError("profile must be an ICCProfile")
            if profile.num_components != 4:
                raise ValueError("ICC profile must have four-component CMYK color space")
            return cls.from_color_space(profile, _normalized_cmyk(cyan, magenta, yellow, key))
        return cls.srgb(*convert.cmyk_to_srgb(cyan, magenta, yellow, key))

    @classmethod
    def cmyka(
        cls, cyan: float, magenta: float, yellow: float, key: float, alpha: float,
        profile: ICCProfile | None = None,
    ) -> UColor:
        if profile is not None:
            if not isinstance(profile, ICCProfile):
                raise TypeError("profile must be an ICCProfile")
            if profile.num_components != 4:
                raise ValueError("ICC profile must have four-component CMYK color space")
            return cls.from_color_space(profile, _normalized_cmyk(cyan, magenta, yellow, key), alpha)
        return cls.srgb(*convert.cmyk_to_srgb(cyan, magenta, yellow, key), alpha)

    @classmethod
    def display_p3(cls, red: float, green: float, blue: float, alpha: float = 1.0) -> UColor:
        return cls._from_xyz_d65(*convert.display_p3_to_xyz(red, green, blue), alpha)

    @classmethod
    def displayP3(cls, red: float, green: float, blue: float, alpha: float = 1.0) -> UColor:
        return cls.display_p3(red, green, blue, alpha)

    @classmethod
    def linear_display_p3(cls, red: float, green: float, blue: float, alpha: float = 1.0) -> UColor:
        return cls._from_xyz_d65(*convert.linear_display_p3_to_xyz(red, green, blue), alpha)

    @classmethod
    def linearDisplayP3(cls, red: float, green: float, blue: float, alpha: float = 1.0) -> UColor:
        return cls.linear_display_p3(red, green, blue, alpha)

    @classmethod
    def a98_rgb(cls, red: float, green: float, blue: float, alpha: float = 1.0) -> UColor:
        return cls._from_xyz_d65(*convert.a98_rgb_to_xyz_d65(red, green, blue), alpha)

    @classmethod
    def a98Rgb(cls, red: float, green: float, blue: float, alpha: float = 1.0) -> UColor:
        return cls.a98_rgb(red, green, blue, alpha)

    @classmethod
    def rec2020(cls, red: float, green: float, blue: float, alpha: float = 1.0) -> UColor:
        return cls._from_xyz_d65(*convert.rec2020_rgb_to_xyz_d65(red, green, blue), alpha)

    @classmethod
    def prophoto_rgb(cls, red: float, green: float, blue: float, alpha: float = 1.0) -> UColor:
        return cls._from_xyz_d65(*convert.prophoto_rgb_to_xyz_d65(red, green, blue), alpha)

    @classmethod
    def proPhotoRgb(cls, red: float, green: float, blue: float, alpha: float = 1.0) -> UColor:
        return cls.prophoto_rgb(red, green, blue, alpha)

    @classmethod
    def xyz_d65(cls, x: float, y: float, z: float, alpha: float = 1.0) -> UColor:
        return cls._from_xyz_d65(x, y, z, alpha)

    @classmethod
    def xyzD65(cls, x: float, y: float, z: float, alpha: float = 1.0) -> UColor:
        return cls.xyz_d65(x, y, z, alpha)

    @classmethod
    def xyz_d50(cls, x: float, y: float, z: float, alpha: float = 1.0) -> UColor:
        return cls._from_xyz_d65(*convert.xyz_d50_to_d65(x, y, z), alpha)

    @classmethod
    def xyzD50(cls, x: float, y: float, z: float, alpha: float = 1.0) -> UColor:
        return cls.xyz_d50(x, y, z, alpha)

    @classmethod
    def from_color_space(cls, color_space: ColorSpace, components: tuple[float, ...] | list[float], alpha: float = 1.0) -> UColor:
        if not isinstance(color_space, ColorSpace):
            raise TypeError("color_space must be a ColorSpace")
        if components is None:
            raise TypeError("components must not be None")
        values = tuple(float(value) for value in components)
        if len(values) != color_space.num_components:
            raise ValueError(f"Expected {color_space.num_components} components for {color_space.name}")
        for index, value in enumerate(values):
            convert.require_finite(f"Color-space component {index}", value)
        try:
            xyz_d50 = tuple(color_space.to_xyz_d50(values))
        except OverflowError as exc:
            raise ValueError("Color-space conversion overflowed for the supplied components") from exc
        if len(xyz_d50) != 3 or not all(math.isfinite(value) for value in xyz_d50):
            raise ValueError("ColorSpace.to_xyz_d50 must return three finite XYZ values")
        return cls._from_xyz_d65(*convert.xyz_d50_to_d65(*xyz_d50), alpha)

    @classmethod
    def fromColorSpace(cls, color_space: ColorSpace, *components: object, alpha: float = 1.0) -> UColor:
        components, alpha = _components_and_alpha(components, alpha)
        values = _unpack_components(components)
        return cls.from_color_space(color_space, values, alpha)

    @classmethod
    def from_icc_profile(cls, profile: ICCProfile, components: tuple[float, ...] | list[float], alpha: float = 1.0) -> UColor:
        if not isinstance(profile, ICCProfile):
            raise TypeError("profile must be an ICCProfile")
        return cls.from_color_space(profile, components, alpha)

    @classmethod
    def fromICCProfile(cls, profile: ICCProfile, *components: object, alpha: float = 1.0) -> UColor:
        components, alpha = _components_and_alpha(components, alpha)
        values = _unpack_components(components)
        return cls.from_icc_profile(profile, values, alpha)

    def to_color_space(self, color_space: ColorSpace) -> tuple[float, ...]:
        if not isinstance(color_space, ColorSpace):
            raise TypeError("color_space must be a ColorSpace")
        xyz_d50 = convert.xyz_d65_to_d50(self._x, self._y, self._z)
        values = tuple(float(value) for value in color_space.from_xyz_d50(xyz_d50))
        if len(values) != color_space.num_components or not all(math.isfinite(value) for value in values):
            raise ValueError("ColorSpace.from_xyz_d50 returned invalid components")
        return values

    def toColorSpace(self, color_space: ColorSpace) -> tuple[float, ...]:
        return self.to_color_space(color_space)

    def to_icc_profile(self, profile: ICCProfile) -> tuple[float, ...]:
        if not isinstance(profile, ICCProfile):
            raise TypeError("profile must be an ICCProfile")
        return self.to_color_space(profile)

    def toICCProfile(self, profile: ICCProfile) -> tuple[float, ...]:
        return self.to_icc_profile(profile)

    def to_rgb(self) -> tuple[int, int, int]:
        return self._r, self._g, self._b

    def toRgb(self) -> tuple[int, int, int]:
        return self.to_rgb()

    def to_rgba(self) -> tuple[int, int, int, int]:
        return self._r, self._g, self._b, self._a

    def toRgba(self) -> tuple[int, int, int, int]:
        return self.to_rgba()

    def alpha(self) -> float:
        return self._alpha

    def to_srgb(self) -> tuple[float, float, float]:
        return convert.xyz_d65_to_srgb(self._x, self._y, self._z)

    def toSrgb(self) -> tuple[float, float, float]:
        return self.to_srgb()

    def to_linear_srgb(self) -> tuple[float, float, float]:
        return convert.xyz_d65_to_linear_srgb(self._x, self._y, self._z)

    def toLinearSrgb(self) -> tuple[float, float, float]:
        return self.to_linear_srgb()

    def to_xyz_d65(self) -> tuple[float, float, float]:
        return self._x, self._y, self._z

    def toXyzD65(self) -> tuple[float, float, float]:
        return self.to_xyz_d65()

    def to_xyz_d50(self) -> tuple[float, float, float]:
        return convert.xyz_d65_to_d50(self._x, self._y, self._z)

    def toXyzD50(self) -> tuple[float, float, float]:
        return self.to_xyz_d50()

    def to_hex(self) -> str:
        return f"#{self._r:02X}{self._g:02X}{self._b:02X}"

    def toHex(self) -> str:
        return self.to_hex()

    def to_hex_with_alpha(self) -> str:
        return f"#{self._r:02X}{self._g:02X}{self._b:02X}{self._a:02X}"

    def toHexWithAlpha(self) -> str:
        return self.to_hex_with_alpha()

    def to_hsl(self) -> tuple[float, float, float]:
        srgb = self.to_srgb()
        return convert.rgb_to_hsl_normalized(*(convert.clamp(channel, 0.0, 1.0) for channel in srgb))

    def toHsl(self) -> tuple[float, float, float]:
        return self.to_hsl()

    def to_linear_display_p3(self) -> tuple[float, float, float]:
        return convert.xyz_d65_to_linear_display_p3(self._x, self._y, self._z)

    def toLinearDisplayP3(self) -> tuple[float, float, float]:
        return self.to_linear_display_p3()

    def to_display_p3(self) -> tuple[float, float, float]:
        return convert.xyz_d65_to_display_p3(self._x, self._y, self._z)

    def toDisplayP3(self) -> tuple[float, float, float]:
        return self.to_display_p3()

    def to_a98_rgb(self) -> tuple[float, float, float]:
        return convert.xyz_d65_to_a98_rgb(self._x, self._y, self._z)

    def toA98Rgb(self) -> tuple[float, float, float]:
        return self.to_a98_rgb()

    def to_rec2020(self) -> tuple[float, float, float]:
        return convert.xyz_d65_to_rec2020(self._x, self._y, self._z)

    def toRec2020(self) -> tuple[float, float, float]:
        return self.to_rec2020()

    def to_prophoto_rgb(self) -> tuple[float, float, float]:
        return convert.xyz_d65_to_prophoto_rgb(self._x, self._y, self._z)

    def toProPhotoRgb(self) -> tuple[float, float, float]:
        return self.to_prophoto_rgb()

    def to_oklab(self) -> tuple[float, float, float]:
        return convert.xyz_d65_to_oklab(self._x, self._y, self._z)

    def toOklab(self) -> tuple[float, float, float]:
        return self.to_oklab()

    def to_oklch(self) -> tuple[float, float, float]:
        return convert.xyz_d65_to_oklch(self._x, self._y, self._z)

    def toOklch(self) -> tuple[float, float, float]:
        return self.to_oklch()

    def to_lab(self) -> tuple[float, float, float]:
        return convert.xyz_d65_to_lab(self._x, self._y, self._z)

    def toLab(self) -> tuple[float, float, float]:
        return self.to_lab()

    def to_lch(self) -> tuple[float, float, float]:
        lightness, a, b = self.to_lab()
        chroma = math.hypot(a, b)
        hue = 0.0 if chroma < 1e-12 else math.degrees(math.atan2(b, a)) % 360.0
        return lightness, chroma, hue

    def toLch(self) -> tuple[float, float, float]:
        return self.to_lch()

    def to_cmyk(self, profile: ICCProfile | None = None) -> tuple[float, float, float, float]:
        if profile is not None:
            if not isinstance(profile, ICCProfile):
                raise TypeError("profile must be an ICCProfile")
            if profile.num_components != 4:
                raise ValueError("ICC profile must have four-component CMYK color space")
            values = self.to_color_space(profile)
            return values[0] * 100.0, values[1] * 100.0, values[2] * 100.0, values[3] * 100.0
        red, green, blue = (convert.clamp(channel, 0.0, 1.0) for channel in self.to_srgb())
        return convert.rgb_to_cmyk(red, green, blue)

    def toCmyk(self, profile: ICCProfile | None = None) -> tuple[float, float, float, float]:
        return self.to_cmyk(profile)

    def composite_on(self, background: UColor) -> UColor:
        if background is None:
            raise TypeError("background must not be None")
        foreground_alpha, background_alpha = self._alpha, background._alpha
        output_alpha = foreground_alpha + background_alpha * (1.0 - foreground_alpha)
        if output_alpha == 0.0:
            return UColor._from_xyz_d65(0.0, 0.0, 0.0, 0.0)
        background_weight = background_alpha * (1.0 - foreground_alpha)
        foreground_xyz = self.to_xyz_d65()
        background_xyz = background.to_xyz_d65()
        out_x, out_y, out_z = tuple(
            (foreground * foreground_alpha + back * background_weight) / output_alpha
            for foreground, back in zip(foreground_xyz, background_xyz)
        )
        return UColor._from_xyz_d65(out_x, out_y, out_z, output_alpha)

    def compositeOn(self, background: UColor) -> UColor:
        return self.composite_on(background)

    def mix(self, other: UColor, amount: float) -> UColor:
        if other is None:
            raise TypeError("other must not be None")
        convert.require_finite("Mix amount", amount)
        if not 0.0 <= amount <= 1.0:
            raise ValueError("Mix amount must be between 0 and 1")
        if amount == 0.0:
            return self
        if amount == 1.0:
            return other
        first, second = self.to_oklab(), other.to_oklab()
        first_weight = (1.0 - amount) * self._alpha
        second_weight = amount * other._alpha
        output_alpha = first_weight + second_weight
        if output_alpha == 0.0:
            return UColor._from_xyz_d65(0.0, 0.0, 0.0, 0.0)
        lightness, axis_a, axis_b = tuple(
            (first[index] * first_weight + second[index] * second_weight) / output_alpha
            for index in range(3)
        )
        return UColor._from_xyz_d65(*convert.oklab_to_xyz_d65(lightness, axis_a, axis_b), output_alpha)

    def lighten(self, amount: float) -> UColor:
        _check_unit_amount("Lighten amount", amount)
        lightness, chroma, hue = self.to_oklch()
        return UColor._from_xyz_d65(*convert.oklch_to_xyz_d65(min(1.0, lightness + amount), chroma, hue), self._alpha)

    def darken(self, amount: float) -> UColor:
        _check_unit_amount("Darken amount", amount)
        lightness, chroma, hue = self.to_oklch()
        return UColor._from_xyz_d65(*convert.oklch_to_xyz_d65(max(0.0, lightness - amount), chroma, hue), self._alpha)

    def saturate(self, amount: float) -> UColor:
        convert.require_finite("Saturation amount", amount)
        lightness, chroma, hue = self.to_oklch()
        return UColor._from_xyz_d65(*convert.oklch_to_xyz_d65(lightness, max(0.0, chroma + amount), hue), self._alpha)

    def relative_luminance(self) -> float:
        self._require_opaque_for_contrast()
        red, green, blue = (convert.snap_unit(value) for value in self.to_linear_srgb())
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue

    def relativeLuminance(self) -> float:
        return self.relative_luminance()

    def contrast_ratio(self, other: UColor) -> float:
        if other is None:
            raise TypeError("other must not be None")
        first, second = self.relative_luminance(), other.relative_luminance()
        lighter, darker = max(first, second), min(first, second)
        return (lighter + 0.05) / (darker + 0.05)

    def contrastRatio(self, other: UColor) -> float:
        return self.contrast_ratio(other)

    def best_text_color(self) -> UColor:
        black, white = UColor.rgb(0, 0, 0), UColor.rgb(255, 255, 255)
        return black if self.contrast_ratio(black) >= self.contrast_ratio(white) else white

    def bestTextColor(self) -> UColor:
        return self.best_text_color()

    @staticmethod
    def gradient(start: UColor, end: UColor, steps: int) -> tuple[UColor, ...]:
        if start is None or end is None:
            raise TypeError("gradient endpoints must not be None")
        if steps < 1:
            raise ValueError("steps must be at least 1")
        if steps == 1:
            return (start,)
        return tuple(start.mix(end, index / (steps - 1)) for index in range(steps))

    @staticmethod
    def rainbow(steps: int) -> tuple[UColor, ...]:
        if steps < 1:
            raise ValueError("steps must be at least 1")
        return tuple(UColor.oklch(0.72, 0.16, 360.0 * index / steps) for index in range(steps))

    @staticmethod
    def reset() -> str:
        return "\x1b[0m"

    @staticmethod
    def strip(text: str | None) -> str | None:
        return terminal_text.strip(text)

    @staticmethod
    def visible_length(text: str) -> int:
        return terminal_text.visible_length(text)

    @staticmethod
    def visibleLength(text: str) -> int:
        return UColor.visible_length(text)

    @staticmethod
    def escape_ansi(text: str) -> str:
        return terminal_text.escape_controls(text)

    @staticmethod
    def escapeAnsi(text: str) -> str:
        return UColor.escape_ansi(text)

    @staticmethod
    def link(text: str, url: str) -> str:
        return terminal_text.link(text, url, effective_mode() is not ColorMode.NONE)

    @staticmethod
    def force_mode(mode: ColorMode) -> None:
        _force_mode(mode)

    @staticmethod
    def forceMode(mode: ColorMode) -> None:
        UColor.force_mode(mode)

    @staticmethod
    def set_terminal_palette(palette: TerminalPalette) -> None:
        global _terminal_palette
        if palette is None:
            raise TypeError("palette must not be None")
        if not isinstance(palette, TerminalPalette):
            raise TypeError("palette must be a TerminalPalette")
        _terminal_palette = palette

    @staticmethod
    def setTerminalPalette(palette: TerminalPalette) -> None:
        UColor.set_terminal_palette(palette)

    @staticmethod
    def reset_terminal_palette() -> None:
        UColor.set_terminal_palette(TerminalPalette.standard())

    @staticmethod
    def resetTerminalPalette() -> None:
        UColor.reset_terminal_palette()

    @staticmethod
    def get_terminal_palette() -> TerminalPalette:
        return _terminal_palette

    @staticmethod
    def getTerminalPalette() -> TerminalPalette:
        return UColor.get_terminal_palette()

    @staticmethod
    def is_supported() -> bool:
        return _is_supported()

    @staticmethod
    def isSupported() -> bool:
        return UColor.is_supported()

    @staticmethod
    def is_24bit_supported() -> bool:
        return _is_24bit_supported()

    @staticmethod
    def is24BitSupported() -> bool:
        return UColor.is_24bit_supported()

    def fg(self) -> str:
        mode = effective_mode()
        if mode is ColorMode.NONE:
            return ""
        if self._alpha != 1.0:
            raise RuntimeError("ANSI terminals do not support alpha; composite this color over an opaque color first")
        if mode is ColorMode.COLORS_16:
            index = _terminal_palette.nearest16(self._r, self._g, self._b)
            code = 30 + index if index < 8 else 90 + index - 8
            return f"\x1b[{code}m"
        if mode is ColorMode.COLORS_256:
            return f"\x1b[38;5;{_terminal_palette.nearest256(self._r, self._g, self._b)}m"
        return f"\x1b[38;2;{self._r};{self._g};{self._b}m"

    def bg(self) -> str:
        mode = effective_mode()
        if mode is ColorMode.NONE:
            return ""
        if self._alpha != 1.0:
            raise RuntimeError("ANSI terminals do not support alpha; composite this color over an opaque color first")
        if mode is ColorMode.COLORS_16:
            index = _terminal_palette.nearest16(self._r, self._g, self._b)
            code = 40 + index if index < 8 else 100 + index - 8
            return f"\x1b[{code}m"
        if mode is ColorMode.COLORS_256:
            return f"\x1b[48;5;{_terminal_palette.nearest256(self._r, self._g, self._b)}m"
        return f"\x1b[48;2;{self._r};{self._g};{self._b}m"

    def wrap(self, text: str) -> str:
        if effective_mode() is ColorMode.NONE:
            return text
        return self.fg() + text + self.reset()

    def wrap_bg(self, text: str) -> str:
        if effective_mode() is ColorMode.NONE:
            return text
        return self.bg() + text + self.reset()

    def wrapBg(self, text: str) -> str:
        return self.wrap_bg(text)

    def bold(self) -> StyledColor:
        return StyledColor(self, None).bold()

    def dim(self) -> StyledColor:
        return StyledColor(self, None).dim()

    def italic(self) -> StyledColor:
        return StyledColor(self, None).italic()

    def underline(self) -> StyledColor:
        return StyledColor(self, None).underline()

    def blink(self) -> StyledColor:
        return StyledColor(self, None).blink()

    def reverse(self) -> StyledColor:
        return StyledColor(self, None).reverse()

    def strikethrough(self) -> StyledColor:
        return StyledColor(self, None).strikethrough()

    def on(self, background: UColor) -> StyledColor:
        if background is None:
            raise TypeError("background must not be None")
        return StyledColor(self, background)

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

    def _require_opaque_for_contrast(self) -> None:
        if self._alpha != 1.0:
            raise RuntimeError("WCAG contrast requires opaque colors; composite this color over an opaque color first")

    def __repr__(self) -> str:
        if self._is_srgb_equivalent():
            if self._alpha == 1.0:
                return f"UColor(r={self._r}, g={self._g}, b={self._b})"
            return f"UColor(r={self._r}, g={self._g}, b={self._b}, alpha={self._alpha})"
        return f"UColor(xyzD65=({self._x}, {self._y}, {self._z}), rgba=({self._r}, {self._g}, {self._b}), alpha={self._alpha})"

    def __str__(self) -> str:
        return self.__repr__()

    def toString(self) -> str:
        return self.__repr__()

    def _is_srgb_equivalent(self) -> bool:
        xyz = convert.srgb_to_xyz(self._r / 255.0, self._g / 255.0, self._b / 255.0)
        return xyz == (self._x, self._y, self._z)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, UColor):
            return NotImplemented
        return (self._x, self._y, self._z, self._alpha) == (other._x, other._y, other._z, other._alpha)

    def __hash__(self) -> int:
        return hash((self._x, self._y, self._z, self._alpha))


def _clamp_byte(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("RGB and alpha channels must be integers")
    return max(0, min(255, value))


def _normalized_cmyk(cyan: float, magenta: float, yellow: float, key: float) -> tuple[float, float, float, float]:
    values = []
    for label, value in (("Cyan", cyan), ("Magenta", magenta), ("Yellow", yellow), ("Key", key)):
        convert.require_finite(label, value)
        values.append(convert.clamp(value, 0.0, 100.0) / 100.0)
    return values[0], values[1], values[2], values[3]


def _check_unit_amount(name: str, amount: float) -> None:
    convert.require_finite(name, amount)
    if not 0.0 <= amount <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1")


def _components_and_alpha(components: tuple[object, ...], alpha: float) -> tuple[tuple[object, ...], float]:
    if len(components) == 2 and not isinstance(components[0], (int, float)) and isinstance(components[1], (int, float)):
        return (components[0],), float(components[1])
    return components, alpha


def _unpack_components(components: tuple[object, ...]) -> tuple[float, ...]:
    if len(components) == 1 and not isinstance(components[0], (int, float)):
        value = components[0]
        if value is None:
            raise TypeError("components must not be None")
        if not isinstance(value, Iterable):
            raise TypeError("components must be an iterable of numbers")
        return tuple(float(channel) for channel in cast(Iterable[float], value))
    return tuple(float(channel) for channel in cast(Iterable[float], components))
