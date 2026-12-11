"""One-for-one pytest translation of the Java JUnit contract suite.

The IDs below are the original Java class and @Test method names. Assertions
use the Java-style UColor camelCase API wherever it is public in Java. Python
adaptations are intentional: arrays/lists become tuples, Java null/argument/state
exceptions become TypeError/ValueError/RuntimeError, and java.awt ColorSpace / ICC
are represented by the Python ColorSpace protocol and optional Pillow adapter.
"""

from __future__ import annotations

import contextlib
import io
import math
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from ucolor import (
    ColorMode,
    ColorSpace,
    ICCProfile,
    LinearSRGBColorSpace,
    SRGBColorSpace,
    TerminalPalette,
    UColor,
    XYZD50ColorSpace,
)
from ucolor.color_convert import rgb_to_256, standard_xterm256_palette_copy
from ucolor.color_mode import detect_mode
from ucolor.css_colors import names as css_names, size as css_size


class _JavaRandom:
    """java.util.Random's 48-bit generator, for identical deterministic samples."""

    _MULTIPLIER = 0x5DEECE66D
    _ADDEND = 0xB
    _MASK = (1 << 48) - 1

    def __init__(self, seed: int) -> None:
        self._seed = (seed ^ self._MULTIPLIER) & self._MASK

    def _next(self, bits: int) -> int:
        self._seed = (self._seed * self._MULTIPLIER + self._ADDEND) & self._MASK
        return self._seed >> (48 - bits)

    def next_double(self) -> float:
        return ((self._next(26) << 27) + self._next(27)) / float(1 << 53)


def _equal(expected: object, actual: object, message: str = "") -> None:
    assert actual == expected, message


def _close(expected: Any, actual: Any, tolerance: float, message: str = "") -> None:
    assert len(expected) == len(actual), message or "component count differs"
    assert tuple(actual) == pytest.approx(tuple(expected), rel=0.0, abs=tolerance), message


def _hue_close(expected: float, actual: float, tolerance: float, message: str = "") -> None:
    difference = abs(expected - actual) % 360.0
    difference = min(difference, 360.0 - difference)
    assert difference <= tolerance, f"{message}: expected hue {expected}, got {actual} (delta {difference})"


def _rgb_close(expected: tuple[int, int, int], actual: tuple[int, int, int], tolerance: int) -> None:
    assert len(actual) == len(expected)
    for index, (wanted, got) in enumerate(zip(expected, actual)):
        assert abs(wanted - got) <= tolerance, f"channel {index}: expected {wanted} ± {tolerance}, got {got}"


def _raises(expected: type[BaseException] | tuple[type[BaseException], ...], action: Callable[[], object]) -> None:
    with pytest.raises(expected):
        action()


def _checks(*checks: Callable[[], object]) -> None:
    for check in checks:
        check()


@pytest.fixture(autouse=True)
def _isolate_java_global_terminal_state():
    UColor.forceMode(ColorMode.TRUE_COLOR)
    UColor.resetTerminalPalette()
    yield
    UColor.forceMode(ColorMode.TRUE_COLOR)
    UColor.resetTerminalPalette()


class _GrayColorSpace(ColorSpace):
    """Reversible one-channel stand-in for the JDK's built-in gray space."""

    def __init__(self) -> None:
        super().__init__(1, "test gray")

    def to_xyz_d50(self, components: tuple[float, ...]) -> tuple[float, float, float]:
        gray = components[0]
        return gray, gray, gray

    def from_xyz_d50(self, xyz: tuple[float, float, float]) -> tuple[float, ...]:
        return ((xyz[0] + xyz[1] + xyz[2]) / 3.0,)


class _GrayICCProfileMetadata:
    """Minimal metadata-only profile used to test ICC component-count rejection."""

    class _Profile:
        xcolor_space = b"GRAY"

    profile = _Profile()


class _StubColorSpace(ColorSpace):
    def __init__(self, xyz: object, native: object) -> None:
        super().__init__(3, "test stub")
        self.xyz = xyz
        self.native = native

    def to_xyz_d50(self, components: tuple[float, ...]) -> tuple[float, float, float]:
        return self.xyz  # type: ignore[return-value]

    def from_xyz_d50(self, xyz: tuple[float, float, float]) -> tuple[float, ...]:
        return self.native  # type: ignore[return-value]


def _color_conversion_primary_white_points() -> None:
    _equal((0.0, 0.0, 0.0), UColor.rgb(0, 0, 0).toXyzD65())
    _close((0.4123907993, 0.2126390059, 0.0193308187), UColor.rgb(255, 0, 0).toXyzD65(), 1e-10)
    _close((0.9504559271, 1.0000000001, 1.0890577509), UColor.rgb(255, 255, 255).toXyzD65(), 1e-9)
    _close((1, 0, 0), UColor.rgb(255, 0, 0).toSrgb(), 1e-9)
    _close((1, 1, 1), UColor.rgb(255, 255, 255).toSrgb(), 1e-9)


def _color_conversion_deterministic_profiles() -> None:
    random = _JavaRandom(0x5EEDC0DE)
    from ucolor.color_convert import gamma_decode

    for _ in range(96):
        sample = tuple(0.02 + 0.96 * random.next_double() for _ in range(3))
        srgb = UColor.srgb(*sample)
        _close(sample, srgb.toSrgb(), 2e-7, "sRGB")
        linear = srgb.toLinearSrgb()
        _close(tuple(gamma_decode(channel) for channel in sample), linear, 2e-7, "linear sRGB transfer")
        _close(sample, UColor.linearSrgb(*linear).toSrgb(), 2e-7, "sRGB <-> linear sRGB")

        p3 = UColor.displayP3(*sample)
        _close(sample, p3.toDisplayP3(), 2e-6, "Display-P3")
        linear_p3 = UColor.linearDisplayP3(*sample)
        _close(sample, linear_p3.toLinearDisplayP3(), 2e-6, "linear Display-P3")
        linear_p3_values = linear_p3.toLinearDisplayP3()
        _close(sample, UColor.linearDisplayP3(*linear_p3_values).toLinearDisplayP3(), 2e-6,
               "linear Display-P3 identity")
        _close(sample, UColor.a98Rgb(*sample).toA98Rgb(), 4e-5, "A98-RGB")
        _close(sample, UColor.rec2020(*sample).toRec2020(), 4e-5, "Rec. 2020")
        _close(sample, UColor.proPhotoRgb(*sample).toProPhotoRgb(), 4e-5, "ProPhoto RGB")


def _color_conversion_extended_coordinates() -> None:
    _close((1.2, -0.1, 0.5), UColor.srgb(1.2, -0.1, 0.5).toSrgb(), 2e-7)
    _close((1.2, -0.1, 0.5), UColor.linearSrgb(1.2, -0.1, 0.5).toLinearSrgb(), 2e-7)
    _close((-0.2, 0.3, 1.1), UColor.displayP3(-0.2, 0.3, 1.1).toDisplayP3(), 2e-6)
    _close((-0.1, 0.7, 1.1), UColor.a98Rgb(-0.1, 0.7, 1.1).toA98Rgb(), 4e-5)
    _close((-0.1, 0.7, 1.1), UColor.rec2020(-0.1, 0.7, 1.1).toRec2020(), 4e-5)
    _close((-0.05, 0.3, 1.2), UColor.proPhotoRgb(-0.05, 0.3, 1.2).toProPhotoRgb(), 4e-5)
    out_of_gamut = UColor.displayP3(1.2, -0.1, 0.5)
    srgb = out_of_gamut.toSrgb()
    assert srgb[0] > 1.0 or srgb[1] < 0.0
    assert 0 <= out_of_gamut.toRgb()[0] <= 255
    assert 0 <= out_of_gamut.toRgb()[1] <= 255


def _color_conversion_d50_lab_lch_roundtrips() -> None:
    random = _JavaRandom(0xC0104B1E)
    for _ in range(64):
        xyz = tuple(random.next_double() for _ in range(3))
        d65 = UColor.xyzD65(*xyz)
        _close(xyz, d65.toXyzD65(), 0.0, "XYZ D65")
        d50 = d65.toXyzD50()
        _close(xyz, UColor.xyzD50(*d50).toXyzD65(), 3e-6, "XYZ D50/D65 adaptation")
        _close(xyz, UColor.xyzD50(*xyz).toXyzD50(), 3e-6, "XYZ D50 accessor")
        lab = d65.toLab()
        _close(lab, UColor.lab(*lab).toLab(), 2e-4, "CIE Lab")
        lch = d65.toLch()
        lch_rt = UColor.lch(*lch).toLch()
        _close(lch[:2], lch_rt[:2], 2e-4, "CIE LCH L/C")
        if lch[1] > 1e-8:
            _hue_close(lch[2], lch_rt[2], 2e-4, "CIE LCH hue")
        oklab = d65.toOklab()
        _close(oklab, UColor.oklab(*oklab).toOklab(), 2e-6, "OKLab")
        oklch = d65.toOklch()
        oklch_rt = UColor.oklch(*oklch).toOklch()
        _close(oklch[:2], oklch_rt[:2], 2e-6, "OKLCH L/C")
        if oklch[1] > 1e-8:
            _hue_close(oklch[2], oklch_rt[2], 2e-4, "OKLCH hue")


def _color_conversion_hsl_cmyk_edges() -> None:
    random = _JavaRandom(0x48534C4B)
    for _ in range(64):
        hue = random.next_double() * 720.0 - 180.0
        saturation = 1.0 + random.next_double() * 98.0
        lightness = 1.0 + random.next_double() * 98.0
        color = UColor.hsl(hue, saturation, lightness)
        recovered = color.toHsl()
        _hue_close(((hue % 360.0) + 360.0) % 360.0, recovered[0], 1e-6, "HSL hue")
        assert recovered[1] == pytest.approx(saturation, abs=2e-7)
        assert recovered[2] == pytest.approx(lightness, abs=2e-7)
        _close(color.toSrgb(), UColor.hsl(*recovered).toSrgb(), 2e-7, "HSL round trip")
    _close((0, 0, 0, 100), UColor.rgb(0, 0, 0).toCmyk(), 1e-12)
    _close((0, 100, 100, 0), UColor.rgb(255, 0, 0).toCmyk(), 1e-10)
    _close((100, 0, 100, 0), UColor.rgb(0, 255, 0).toCmyk(), 1e-10)
    _close((100, 100, 0, 0), UColor.rgb(0, 0, 255).toCmyk(), 1e-10)
    _equal((0, 0, 0), UColor.cmyk(50, 50, 50, 100).toRgb())
    _equal((255, 255, 255), UColor.cmyk(0, 0, 0, 0).toRgb())
    _equal((0, 128, 255), UColor.cmyk(100, 50, 0, 0).toRgb())
    _equal((0, 255, 255), UColor.cmyk(120, -10, 0, 0).toRgb())


def _color_conversion_alpha_precision() -> None:
    alpha = 0.123456789123
    color = UColor.displayP3(0.2, 0.4, 0.6, alpha)
    _equal(alpha, color.alpha())
    _equal(31, color.toRgba()[3])
    _equal(0.0, UColor.xyzD65(0.2, 0.3, 0.4, -3).alpha())
    _equal(1.0, UColor.xyzD65(0.2, 0.3, 0.4, 3).alpha())
    _equal(1.0, UColor.rgb(1, 2, 3).alpha())
    background = UColor.rgba(10, 20, 30, 100)
    _equal(alpha, color.lighten(0.1).alpha())
    _equal(alpha, color.darken(0.1).alpha())
    _equal(alpha, color.saturate(0.05).alpha())
    expected_composite_alpha = 1 - (1 - alpha) * (1 - background.alpha())
    assert color.compositeOn(background).alpha() == pytest.approx(expected_composite_alpha, abs=1e-15)
    expected_mix_alpha = 0.5 * alpha + 0.5 * background.alpha()
    assert color.mix(background, 0.5).alpha() == pytest.approx(expected_mix_alpha, abs=1e-15)


def _color_conversion_nonfinite_values() -> None:
    nan, inf = float("nan"), float("inf")
    invalid_factories = (
        lambda: UColor.srgb(nan, 0, 0), lambda: UColor.srgb(0, inf, 0),
        lambda: UColor.linearSrgb(0, 0, -inf), lambda: UColor.hsl(nan, 50, 50),
        lambda: UColor.hwb(0, 50, inf), lambda: UColor.displayP3(nan, 0, 0),
        lambda: UColor.linearDisplayP3(0, inf, 0), lambda: UColor.a98Rgb(0, 0, nan),
        lambda: UColor.rec2020(0, inf, 0), lambda: UColor.proPhotoRgb(nan, 0, 0),
        lambda: UColor.xyzD65(0, nan, 0), lambda: UColor.xyzD50(0, 0, inf),
        lambda: UColor.lab(nan, 0, 0), lambda: UColor.lch(50, inf, 0),
        lambda: UColor.oklab(0.5, 0, nan), lambda: UColor.oklch(0.5, inf, 0),
        lambda: UColor.cmyk(0, 0, nan, 0), lambda: UColor.srgb(0, 0, 0, nan),
    )
    for factory in invalid_factories:
        _raises(ValueError, factory)
    opaque = UColor.rgb(20, 30, 40)
    _raises(ValueError, lambda: opaque.mix(UColor.rgb(1, 2, 3), nan))
    _raises(ValueError, lambda: opaque.lighten(inf))
    _raises(ValueError, lambda: opaque.darken(-inf))
    _raises(ValueError, lambda: opaque.saturate(nan))
    _raises(ValueError, lambda: UColor.oklch(0.5, -0.1, 0))
    _raises(ValueError, lambda: UColor.lch(50, -1, 0))


def _color_conversion_color_spaces_icc() -> None:
    spaces: tuple[ColorSpace, ...] = (
        SRGBColorSpace(), LinearSRGBColorSpace(), XYZD50ColorSpace(), _GrayColorSpace()
    )
    source = UColor.rgb(73, 126, 201)
    for space in spaces:
        native = source.toColorSpace(space)
        assert len(native) == space.num_components
        assert all(math.isfinite(value) for value in native)
        round_trip = UColor.fromColorSpace(space, native, alpha=0.37)
        _close(native, round_trip.toColorSpace(space), 3e-3, f"Python ColorSpace {space.name}")
        _equal(0.37, round_trip.alpha())
    srgb = SRGBColorSpace()
    values = [0.2, 0.4, 0.6]
    converted = UColor.fromColorSpace(srgb, values, alpha=0.625)
    values[0] = 0.99
    _equal(0.625, converted.alpha())
    _close((0.2, 0.4, 0.6), converted.toColorSpace(srgb), 2e-3)

    image_cms = pytest.importorskip("PIL.ImageCms")
    profile = ICCProfile(image_cms.ImageCmsProfile(image_cms.createProfile("sRGB")).tobytes())
    from_icc = UColor.fromICCProfile(profile, (0.2, 0.4, 0.6), alpha=0.8)
    _equal(0.8, from_icc.alpha())
    _close((0.2, 0.4, 0.6), from_icc.toICCProfile(profile), 2e-3)
    _close(from_icc.toColorSpace(profile), from_icc.toICCProfile(profile), 0.0)


def _color_conversion_invalid_spaces_icc() -> None:
    _raises(TypeError, lambda: UColor.fromColorSpace(None, 0.1, 0.2, 0.3))
    _raises(TypeError, lambda: UColor.fromColorSpace(SRGBColorSpace(), None))
    _raises(ValueError, lambda: UColor.fromColorSpace(SRGBColorSpace(), (0.1, 0.2)))
    _raises(ValueError, lambda: UColor.fromColorSpace(SRGBColorSpace(), (0.1, float("nan"), 0.3)))
    _raises(ValueError, lambda: UColor.fromColorSpace(SRGBColorSpace(), (0.1, sys.float_info.max, 0.3)))
    _raises(TypeError, lambda: UColor.rgb(1, 2, 3).toColorSpace(None))
    _raises(TypeError, lambda: UColor.fromICCProfile(None, 0.1, 0.2, 0.3))
    _raises(TypeError, lambda: UColor.rgb(1, 2, 3).toICCProfile(None))

    cms = pytest.importorskip("PIL.ImageCms")
    profile = ICCProfile(cms.ImageCmsProfile(cms.createProfile("sRGB")).tobytes())
    _raises(TypeError, lambda: UColor.fromICCProfile(profile, None))
    _raises(ValueError, lambda: UColor.fromICCProfile(profile, (0.1, 0.2)))
    gray_profile = ICCProfile(_GrayICCProfileMetadata())
    _raises(ValueError, lambda: UColor.fromICCProfile(gray_profile, 0.1, 0.2, 0.3))
    # In Python None selects generic CMYK conversion; an arbitrary object reaches the ICC type guard.
    _raises(TypeError, lambda: UColor.cmyk(0, 0, 0, 0, object()))
    _raises(TypeError, lambda: UColor.rgb(1, 2, 3).toCmyk(object()))

    for bad_xyz in (None, (0, 0), (float("nan"), 0, 0)):
        _raises((TypeError, ValueError), lambda bad_xyz=bad_xyz: UColor.fromColorSpace(
            _StubColorSpace(bad_xyz, (0, 0, 0)), (0, 0, 0)))
    for bad_native in ((0, float("inf"), 0), (0, 0), None):
        _raises((TypeError, ValueError), lambda bad_native=bad_native: UColor.rgb(1, 2, 3).toColorSpace(
            _StubColorSpace((0, 0, 0), bad_native)))


# ColorFeaturesTest cases.
def _feature_rgba_hex_roundtrip() -> None:
    color = UColor.hex("#F008")
    _equal((255, 0, 0, 136), color.toRgba())
    _equal("#FF000088", color.toHexWithAlpha())
    _equal(color.toRgba(), UColor.hex(color.toHexWithAlpha()).toRgba())
    _equal("#FF0000", color.toHex())


def _feature_rgba_clamp_equality() -> None:
    _equal((255, 0, 50, 255), UColor.rgba(300, -1, 50, 300).toRgba())
    assert UColor.rgb(1, 2, 3) != UColor.rgba(1, 2, 3, 254)


def _feature_transparent() -> None:
    _equal((0, 0, 0, 0), UColor.css("transparent").toRgba())
    _equal((17, 34, 51, 128), UColor.hex("#11223380").toRgba())


def _feature_alpha_terminal() -> None:
    translucent = UColor.rgba(255, 0, 0, 128)
    _raises(RuntimeError, translucent.fg)
    _raises(RuntimeError, lambda: translucent.wrap("text"))
    UColor.forceMode(ColorMode.NONE)
    _equal("text", translucent.wrap("text"))


def _feature_composite_style_background() -> None:
    foreground, white = UColor.rgba(255, 0, 0, 128), UColor.rgb(255, 255, 255)
    _equal((255, 187, 187, 255), foreground.compositeOn(white).toRgba())
    UColor.forceMode(ColorMode.TRUE_COLOR)
    styled = foreground.on(white).wrap("X")
    assert "\x1b[38;2;255;187;187m" in styled
    assert "\x1b[48;2;255;255;255m" in styled


def _feature_cmyk() -> None:
    _equal((255, 0, 0), UColor.cmyk(0, 100, 100, 0).toRgb())
    _equal((0, 0, 0), UColor.cmyk(0, 0, 0, 100).toRgb())
    _close((0, 100, 100, 0), UColor.rgb(255, 0, 0).toCmyk(), 1e-9)
    _close((0, 0, 0, 100), UColor.rgb(0, 0, 0).toCmyk(), 1e-9)


def _feature_display_p3_srgb() -> None:
    _equal((255, 0, 0), UColor.displayP3(1, 0, 0).toRgb())
    _equal((0, 255, 0), UColor.displayP3(0, 1, 0).toRgb())
    original = UColor.rgb(64, 128, 192)
    _rgb_close(original.toRgb(), UColor.displayP3(*original.toDisplayP3()).toRgb(), 1)


def _feature_mix_gradient_rainbow() -> None:
    red, blue = UColor.css("red"), UColor.css("blue")
    _equal(red, red.mix(blue, 0))
    _equal(blue, red.mix(blue, 1))
    assert red != red.mix(blue, 0.5)
    _raises(ValueError, lambda: red.mix(blue, 1.1))
    gradient = UColor.gradient(red, blue, 5)
    _equal(5, len(gradient))
    _equal(red, gradient[0])
    _equal(blue, gradient[4])
    _raises((AttributeError, TypeError), lambda: gradient.append(red))
    _equal(7, len(UColor.rainbow(7)))
    _raises(ValueError, lambda: UColor.rainbow(0))


def _feature_lightness_chroma() -> None:
    source = UColor.rgb(120, 100, 80)
    original = source.toOklch()
    assert source.lighten(0.1).toOklch()[0] > original[0]
    assert source.darken(0.1).toOklch()[0] < original[0]
    assert source.saturate(0.05).toOklch()[1] > original[1]
    _raises(ValueError, lambda: source.lighten(1.1))


def _feature_wcag() -> None:
    black, white = UColor.rgb(0, 0, 0), UColor.rgb(255, 255, 255)
    _equal(21.0, black.contrastRatio(white))
    _equal(black, white.bestTextColor())
    _equal(white, black.bestTextColor())
    _raises(RuntimeError, lambda: UColor.rgba(255, 255, 255, 128).relativeLuminance())


# ConversionTest cases.
def _conversion_rgb_hex() -> None:
    color = UColor.rgb(255, 100, 50)
    _equal("#FF6432", color.toHex())
    _equal(color.toRgb(), UColor.hex(color.toHex()).toRgb())


def _conversion_hex_rgb() -> None:
    _equal((255, 100, 50), UColor.hex("#FF6432").toRgb())


def _conversion_hex_shorthand() -> None:
    _equal((255, 0, 0), UColor.hex("#F00").toRgb())


def _conversion_hsl_roundtrip() -> None:
    original = (173, 216, 230)
    _rgb_close(original, UColor.hsl(*UColor.rgb(*original).toHsl()).toRgb(), 1)


def _conversion_oklch_roundtrip() -> None:
    original = (255, 100, 50)
    _rgb_close(original, UColor.oklch(*UColor.rgb(*original).toOklch()).toRgb(), 2)


def _conversion_css_all_formats() -> None:
    color = UColor.css("coral")
    _equal((255, 127, 80), color.toRgb())
    _equal("#FF7F50", color.toHex())
    assert color.toHsl() is not None
    assert color.toOklch() is not None


# CssColorParserCoverageTest cases.
def _css_entire_named_catalog() -> None:
    from test_css_color_parser import CSS_COLOR_CATALOG

    expected: set[str] = set()
    for row in CSS_COLOR_CATALOG.splitlines():
        if not row.strip():
            continue
        name, hex_value = row.split("=")
        expected.add(name)
        _equal(f"#{hex_value}", UColor.css(name).toHex(), name)
        _equal(f"#{hex_value}", UColor.css(name.upper()).toHex(), name)
    _equal(148, len(expected))
    _equal(148, css_size())
    _equal(frozenset(expected), css_names())
    _raises(AttributeError, lambda: css_names().add("not-a-css-color"))


def _css_aliases_transparent() -> None:
    _equal(UColor.css("aqua"), UColor.css("cyan"))
    _equal(UColor.css("fuchsia"), UColor.css("magenta"))
    _equal(UColor.css("gray"), UColor.css("grey"))
    _equal(UColor.css("darkgray"), UColor.css("darkgrey"))
    _equal(UColor.css("lightslategray"), UColor.css("lightslategrey"))
    assert "transparent" not in css_names()
    _equal((0, 0, 0, 0), UColor.css("transparent").toRgba())
    _equal(0.0, UColor.css("transparent").alpha())


def _css_hex_rgb_forms_fractional() -> None:
    _equal(UColor.hex("#abc"), UColor.css("  #abc  "))
    _equal((170, 187, 204, 255), UColor.css("#abc").toRgba())
    _equal((170, 187, 204, 221), UColor.css("#abcd").toRgba())
    _equal((170, 187, 204, 255), UColor.css("#AABBCC").toRgba())
    _equal((170, 187, 204, 128), UColor.css("#aabbcc80").toRgba())
    _equal((255, 0, 127, 128), UColor.css("RGB(255 0 127.4 / 50%)").toRgba())
    _equal((0, 255, 0, 64), UColor.css("rgba(0, 255, 0, 0.25)").toRgba())
    _close((0.5, 0, 0.5), UColor.css("rgb(50% 0% 50%)").toSrgb(), 1e-8)
    fractional = UColor.css("rgb(127.5 10.25 20.5 / 10%)")
    _close((0.5, 10.25 / 255.0, 20.5 / 255.0), fractional.toSrgb(), 1e-9)
    _equal(0.1, fractional.alpha())
    _close((0, 0, 0), UColor.css("rgb(none none none / none)").toSrgb(), 0.0)


def _css_rgb_clamp() -> None:
    _equal((0, 255, 255, 255), UColor.css("rgb(-10 300 999 / 150%)").toRgba())
    _equal((1, 0, 0, 0), UColor.css("rgb(1 0 0 / -20%)").toRgba())
    _equal(0.0, UColor.css("rgb(1 0 0 / -0.2)").alpha())
    _equal(1.0, UColor.css("rgb(1 0 0 / 1.2)").alpha())


def _css_hsl_hwb_boundaries() -> None:
    cyan = UColor.css("hsl(180deg 100% 50%)").toRgb()
    for angle in ("200grad", "3.141592653589793rad", "0.5turn"):
        _equal(cyan, UColor.css(f"hsl({angle} 100% 50%)").toRgb())
    _equal(UColor.css("hsl(0 100% 50%)").toRgb(), UColor.css("hsl(720 100% 50%)").toRgb())
    _equal((255, 0, 0, 128), UColor.css("hsla(-360 100% 50% / 50%)").toRgba())
    _equal((255, 255, 255), UColor.css("hsl(0 100% 150%)").toRgb())
    _equal((0, 0, 0), UColor.css("hsl(0 100% -50%)").toRgb())
    _equal((255, 0, 0), UColor.css("hwb(0 0% 0%)").toRgb())
    _equal((255, 255, 255), UColor.css("hwb(0 100% 0%)").toRgb())
    _close((0.8, 0.2, 0.2), UColor.css("hwb(0 20% 20%)").toSrgb(), 1e-8)
    _close((0.2, 0.2, 0.2), UColor.css("hwb(120 20% 80%)").toSrgb(), 1e-8)
    _close((0.4, 0.4, 0.4), UColor.css("hwb(120 40% 60%)").toSrgb(), 1e-8)
    _equal(0.25, UColor.css("hwb(120 0% 0% / 25%)").alpha())


def _css_lab_oklab_native() -> None:
    _close((50, 0, 0), UColor.css("lab(50 0 0)").toLab(), 1e-4)
    _close((50, 20, 180), UColor.css("lch(50 20 180deg)").toLch(), 1e-3)
    _close((0.5, 0, 0), UColor.css("oklab(50% 0 0)").toOklab(), 2e-6)
    _close((0.5, 0.04, -0.04), UColor.css("oklab(50% 10% -10%)").toOklab(), 2e-6)
    _close((0.7, 0.1, 40), UColor.css("oklch(70% 0.1 40)").toOklch(), 2e-5)
    _close((0.7, 0.1, 40), UColor.css("oklch(70% 25% 44.44444444444444grad)").toOklch(), 2e-5)
    _equal(0.5, UColor.css("lab(50 0 0 / 50%)").alpha())
    _equal(0.25, UColor.css("lch(50 20 180 / 0.25)").alpha())


def _css_color_function_profiles() -> None:
    _close((0.2, 0.3, 0.4), UColor.css("color(srgb 0.2 0.3 0.4)").toSrgb(), 2e-6)
    _close((0.5, 0.25, 0.125), UColor.css("color(srgb-linear 0.5 0.25 0.125)").toLinearSrgb(), 2e-6)
    _close((0.2, 0.3, 0.4), UColor.css("color(display-p3 0.2 0.3 0.4)").toDisplayP3(), 2e-6)
    _close((0.2, 0.3, 0.4), UColor.css("color(a98-rgb 0.2 0.3 0.4)").toA98Rgb(), 2e-5)
    _close((0.2, 0.3, 0.4), UColor.css("color(rec2020 0.2 0.3 0.4)").toRec2020(), 2e-5)
    _close((0.2, 0.3, 0.4), UColor.css("color(prophoto-rgb 0.2 0.3 0.4)").toProPhotoRgb(), 2e-5)
    _close((0.25, 0.5, 0.75), UColor.css("color(xyz 0.25 0.5 0.75)").toXyzD65(), 0.0)
    _close((0.25, 0.5, 0.75), UColor.css("color(xyz-d65 0.25 0.5 0.75 / 25%)").toXyzD65(), 0.0)
    _close((0.25, 0.5, 0.75), UColor.css("color(xyz-d50 0.25 0.5 0.75)").toXyzD50(), 2e-6)
    _close((1, 0, 0), UColor.css("color(display-p3 100% 0% 0% / 0.5)").toDisplayP3(), 2e-6)
    _equal(0.5, UColor.css("color(display-p3 1 0 0 / 50%)").alpha())
    _equal(0.5, UColor.css("color(display-p3 1 0 0 0.5)").alpha())


def _css_malformed_unsupported() -> None:
    _raises(TypeError, lambda: UColor.css(None))
    values = (
        "", "   ", "notacolor", "currentColor", "#12", "#ggg", "#12345",
        "rgb(1 2)", "rgb(1 2 3 4 5)", "rgb(1 2 3 / 0.2 / 0.3)",
        "rgb(1 2 3 /)", "rgb(1 2 3 / 0.2 0.3)", "rgb(1 two 3)",
        "rgb(1 NaN 3)", "rgb(1 Infinity 3)", "hsl(20% 50% 50%)",
        "hsl(10gradx 50% 50%)", "hwb(1 2%)", "lab(50 0)", "lch(50 -1 20)",
        "oklch(0.5 -0.1 20)", "color(unknown-space 0 0 0)", "color(display-p3 0 0)",
        "color(display-p3 0 0 0 / 0.2 / 0.3)", "unsupported(1 2 3)",
    )
    for value in values:
        _raises(ValueError, lambda value=value: UColor.css(value))


def _raises_unknown_css_color() -> None:
    with pytest.raises(ValueError, match="pasunecouleur"):
        UColor.css("pasunecouleur")


JAVA_TEST_CASES: list[tuple[str, Callable[[], object]]] = [
    ("ColorConversionContractTest.sRgbPrimaryAndWhitePointsMatchTheD65ReferenceMatrix", _color_conversion_primary_white_points),
    ("ColorConversionContractTest.deterministicSamplesRoundTripAcrossTheRgbTransferCurves", _color_conversion_deterministic_profiles),
    ("ColorConversionContractTest.extendedAndNegativeCoordinatesArePreservedByMathematicalProfiles", _color_conversion_extended_coordinates),
    ("ColorConversionContractTest.d50D65LabLchOklabAndOklchRoundTripInDoublePrecision", _color_conversion_d50_lab_lch_roundtrips),
    ("ColorConversionContractTest.hslAndCmykOperationsHavePredictableRoundTripsAndEdges", _color_conversion_hsl_cmyk_edges),
    ("ColorConversionContractTest.alphaIsFullPrecisionClampedAndKeptByColorOperations", _color_conversion_alpha_precision),
    ("ColorConversionContractTest.nonFiniteFactoryAndTransformationInputsAreRejected", _color_conversion_nonfinite_values),
    ("ColorConversionContractTest.jdkColorSpacesAndIccProfilesRoundTripThroughTheD50ConnectionSpace", _color_conversion_color_spaces_icc),
    ("ColorConversionContractTest.invalidJdkColorSpaceAndIccInputsAreRejectedBeforeConversion", _color_conversion_invalid_spaces_icc),
    ("ColorFeaturesTest.rgbaAndAlphaHexRoundTrip", _feature_rgba_hex_roundtrip),
    ("ColorFeaturesTest.rgbaClampsAndAlphaParticipatesInEquality", _feature_rgba_clamp_equality),
    ("ColorFeaturesTest.transparentCssKeywordAndHexAreSupported", _feature_transparent),
    ("ColorFeaturesTest.alphaMustBeCompositedBeforePlainTerminalOutput", _feature_alpha_terminal),
    ("ColorFeaturesTest.compositeUsesLinearLightAndCanStyleAgainstAnExplicitBackground", _feature_composite_style_background),
    ("ColorFeaturesTest.cmykConversionsRoundTripPrimaryColorsAndBlack", _feature_cmyk),
    ("ColorFeaturesTest.displayP3ConvertsToAndFromSrgb", _feature_display_p3_srgb),
    ("ColorFeaturesTest.colorMixingAndPaletteHelpersWork", _feature_mix_gradient_rainbow),
    ("ColorFeaturesTest.lightnessAndChromaUtilitiesUseOklch", _feature_lightness_chroma),
    ("ColorFeaturesTest.wcagContrastAndBestTextColorAreAvailableForOpaqueColors", _feature_wcag),
    ("ConversionTest.rgbToHexAndBack", _conversion_rgb_hex),
    ("ConversionTest.hexToRgb", _conversion_hex_rgb),
    ("ConversionTest.hexShorthandToRgb", _conversion_hex_shorthand),
    ("ConversionTest.rgbToHslRoundTrip", _conversion_hsl_roundtrip),
    ("ConversionTest.oklchRoundTrip", _conversion_oklch_roundtrip),
    ("ConversionTest.cssToAllFormats", _conversion_css_all_formats),
    ("CssColorParserCoverageTest.entireCssNamedColorCatalogMatchesTheStandardRgbValues", _css_entire_named_catalog),
    ("CssColorParserCoverageTest.aliasesAndTransparentAreDistinctFromTheNamedColorCatalog", _css_aliases_transparent),
    ("CssColorParserCoverageTest.hexAndRgbSyntaxAcceptsCssFormsAndPreservesFractionalChannels", _css_hex_rgb_forms_fractional),
    ("CssColorParserCoverageTest.rgbChannelsAndAlphaUseTheirSpecifiedClampingRules", _css_rgb_clamp),
    ("CssColorParserCoverageTest.hslAndHwbSupportAngleUnitsPercentagesAlphaAndBoundaryBehavior", _css_hsl_hwb_boundaries),
    ("CssColorParserCoverageTest.labLchOklabAndOklchPreserveTheirNativeCoordinates", _css_lab_oklab_native),
    ("CssColorParserCoverageTest.colorFunctionCoversEverySupportedProfileAndAlphaNotation", _css_color_function_profiles),
    ("CssColorParserCoverageTest.malformedAndUnsupportedCssInputsFailExplicitly", _css_malformed_unsupported),
    ("CssColorsTest.colorCount", lambda: _equal(148, css_size())),
    ("CssColorsTest.red", lambda: _equal((255, 0, 0), UColor.css("red").toRgb())),
    ("CssColorsTest.blue", lambda: _equal((0, 0, 255), UColor.css("blue").toRgb())),
    ("CssColorsTest.lime", lambda: _equal((0, 255, 0), UColor.css("lime").toRgb())),
    ("CssColorsTest.coral", lambda: _equal((255, 127, 80), UColor.css("coral").toRgb())),
    ("CssColorsTest.rebeccapurple", lambda: _equal((102, 51, 153), UColor.css("rebeccapurple").toRgb())),
    ("CssColorsTest.black", lambda: _equal((0, 0, 0), UColor.css("black").toRgb())),
    ("CssColorsTest.white", lambda: _equal((255, 255, 255), UColor.css("white").toRgb())),
    ("CssColorsTest.midnightblue", lambda: _equal((25, 25, 112), UColor.css("midnightblue").toRgb())),
    ("CssColorsTest.gold", lambda: _equal((255, 215, 0), UColor.css("gold").toRgb())),
    ("CssColorsTest.teal", lambda: _equal((0, 128, 128), UColor.css("teal").toRgb())),
    ("CssColorsTest.caseInsensitive", lambda: _checks(
        lambda: _equal(UColor.css("coral").toRgb(), UColor.css("CORAL").toRgb()),
        lambda: _equal(UColor.css("coral").toRgb(), UColor.css("Coral").toRgb()))),
    ("CssColorsTest.unknownColorThrows", lambda: _raises(ValueError, lambda: UColor.css("blurple"))),
    ("CssColorsTest.unknownColorMessage", _raises_unknown_css_color),
]


# ExpandedColorSupportTest cases.
def _expanded_p3_preview() -> None:
    p3_green = UColor.displayP3(0, 1, 0)
    _equal((0, 255, 0), p3_green.toRgb())
    assert p3_green != UColor.rgb(0, 255, 0)
    _close((0, 1, 0), p3_green.toDisplayP3(), 1e-6)
    parsed = UColor.css("color(display-p3 1 0 0)")
    _close((1, 0, 0), parsed.toDisplayP3(), 1e-6)
    assert parsed != UColor.rgb(255, 0, 0)


def _expanded_css_modern_separators() -> None:
    _equal((255, 0, 128, 128), UColor.css("rgb(255 0 128 / 50%)").toRgba())
    _equal((0, 255, 0, 64), UColor.css("rgba(0, 255, 0, 0.25)").toRgba())
    _equal((0, 255, 0), UColor.css("hsl(120deg 100% 50%)").toRgb())
    _equal((0, 255, 0), UColor.css("hwb(120 0% 0%)").toRgb())
    oklch = UColor.css("oklch(70% 0.1 40 / 50%)")
    _equal(128, oklch.toRgba()[3])
    _equal(0.5, oklch.alpha())
    _close((0.7, 0.1), oklch.toOklch()[:2], 1e-6)
    fractional = UColor.css("rgb(127.5 10.25 20.5 / 10%)")
    _close((0.5, 10.25 / 255.0, 20.5 / 255.0), fractional.toSrgb(), 1e-8)
    _equal(0.1, fractional.alpha())


def _expanded_extended_rgb_alpha() -> None:
    extended = UColor.srgb(1.2, -0.1, 0.5, 0.123456789)
    _close((1.2, -0.1, 0.5), extended.toSrgb(), 1e-7)
    _equal(0.123456789, extended.alpha())
    _equal(31, extended.toRgba()[3])
    assert extended != UColor.srgb(1.2, -0.1, 0.5, 0.12345678)
    p3 = UColor.displayP3(1.2, -0.1, 0.5)
    _close((1.2, -0.1, 0.5), p3.toDisplayP3(), 1e-7)
    assert p3.toRgb()[0] <= 255 and p3.toRgb()[1] >= 0
    nearly_opaque = UColor.srgb(1, 0, 0, 0.999)
    _equal(255, nearly_opaque.toRgba()[3])
    _raises(RuntimeError, nearly_opaque.fg)


def _expanded_rgb_profiles_xyz() -> None:
    _close((1.2, -0.1, 0.5), UColor.linearSrgb(1.2, -0.1, 0.5).toLinearSrgb(), 1e-7)
    _close((0.2, 0.3, 0.4), UColor.linearDisplayP3(0.2, 0.3, 0.4).toLinearDisplayP3(), 1e-7)
    _close((-0.1, 0.7, 1.1), UColor.a98Rgb(-0.1, 0.7, 1.1).toA98Rgb(), 1e-6)
    _close((0.012, 0.05, 0.4), UColor.rec2020(0.012, 0.05, 0.4).toRec2020(), 1e-6)
    _close((-0.05, 0.3, 1.2), UColor.proPhotoRgb(-0.05, 0.3, 1.2).toProPhotoRgb(), 1e-6)
    _close((0.25, 0.5, 0.75), UColor.xyzD50(0.25, 0.5, 0.75).toXyzD50(), 1e-7)


def _expanded_profile_api() -> None:
    srgb = SRGBColorSpace()
    values = [0.2, 0.4, 0.6]
    color = UColor.fromColorSpace(srgb, values)
    _close(values, color.toColorSpace(srgb), 2e-3)
    cms = pytest.importorskip("PIL.ImageCms")
    profile = ICCProfile(cms.ImageCmsProfile(cms.createProfile("sRGB")).tobytes())
    from_profile = UColor.fromICCProfile(profile, values)
    _close(values, from_profile.toICCProfile(profile), 2e-3)
    _raises(ValueError, lambda: UColor.fromColorSpace(srgb, (0.2, 0.4)))


def _expanded_css_profiles_lab() -> None:
    _equal((255, 255, 255), UColor.css("lab(100% 0 0)").toRgb())
    _equal((188, 188, 188), UColor.css("color(srgb-linear 0.5 0.5 0.5)").toRgb())
    _close((0.2, 0.3, 0.4), UColor.css("color(display-p3 0.2 0.3 0.4)").toDisplayP3(), 1e-6)
    profiles = ("srgb", "srgb-linear", "a98-rgb", "rec2020", "prophoto-rgb", "xyz-d65", "xyz-d50")
    for profile in profiles:
        if profile == "xyz-d50":
            white = "color(xyz-d50 0.96422 1 0.82521)"
        elif profile == "xyz-d65":
            white = "color(xyz-d65 0.95047 1 1.08883)"
        else:
            white = f"color({profile} 1 1 1)"
        _rgb_close((255, 255, 255), UColor.css(white).toRgb(), 1)
    _raises(ValueError, lambda: UColor.css("color(unknown-space 0 0 0)"))
    lab = UColor.rgb(72, 130, 205).toLab()
    _rgb_close((72, 130, 205), UColor.lab(*lab).toRgb(), 1)


def _expanded_cmyk_rejects_srgb_icc() -> None:
    cms = pytest.importorskip("PIL.ImageCms")
    profile = ICCProfile(cms.ImageCmsProfile(cms.createProfile("sRGB")).tobytes())
    _raises(ValueError, lambda: UColor.cmyk(0, 100, 100, 0, profile))
    _raises(ValueError, lambda: UColor.rgb(20, 30, 40).toCmyk(profile))


def _expanded_custom_terminal_palettes() -> None:
    colors16 = [[0, 0, 0] for _ in range(16)]
    colors16[1] = [255, 0, 0]
    palette16 = TerminalPalette.ansi16(colors16)
    colors16[1][0] = 0
    UColor.setTerminalPalette(palette16)
    UColor.forceMode(ColorMode.COLORS_16)
    _equal("\x1b[31m", UColor.rgb(255, 0, 0).fg())

    colors256 = [[0, 0, 0] for _ in range(256)]
    colors256[42] = [255, 0, 0]
    UColor.setTerminalPalette(TerminalPalette.of([[0, 0, 0] for _ in range(16)], colors256))
    UColor.forceMode(ColorMode.COLORS_256)
    _equal("\x1b[38;5;42m", UColor.rgb(255, 0, 0).fg())


def _expanded_strip_cell_width() -> None:
    ansi = "\x1b[31mred\x1b[0m"
    _equal("red", UColor.strip(ansi))
    _equal("red", UColor.strip("\x1b]8;;https://example.com\x1b\\red\x1b]8;;\x1b\\"))
    _equal("done", UColor.strip("\x1b[2Jdone"))
    _equal("ok", UColor.strip("\x1b]title\x07\x1b[31mok"))
    _equal("", UColor.strip("\x1b]incomplete OSC"))
    _equal("text", UColor.strip("\x1bPignored DCS\x1b\\text"))
    _equal("plain", UColor.strip("\x1b7plain\x1b8"))
    _equal(3, UColor.visibleLength(ansi))
    _equal(1, UColor.visibleLength("e\u0301"))
    _equal(2, UColor.visibleLength("中"))
    _equal(2, UColor.visibleLength("👩‍💻"))
    _equal(2, UColor.visibleLength("❤️"))
    _equal(6, UColor.visibleLength("alpha\nlonger"))


def _expanded_safe_links() -> None:
    _equal("A␛[31mB", UColor.escapeAnsi("A\x1b[31mB"))
    _raises(ValueError, lambda: UColor.link("open", "https://example.com\x1b]8;;bad"))
    UColor.forceMode(ColorMode.TRUE_COLOR)
    link = UColor.link("open", "https://example.com")
    assert link.startswith("\x1b]8;;https://example.com\x1b\\")
    _equal("open", UColor.strip(link))
    UColor.forceMode(ColorMode.NONE)
    _equal("open", UColor.link("open", "https://example.com"))


# HslTest cases.
def _hsl_red() -> None:
    _rgb_close((255, 0, 0), UColor.hsl(0, 100, 50).toRgb(), 1)


def _hsl_green() -> None:
    _rgb_close((0, 255, 0), UColor.hsl(120, 100, 50).toRgb(), 1)


def _hsl_blue() -> None:
    _rgb_close((0, 0, 255), UColor.hsl(240, 100, 50).toRgb(), 1)


def _hsl_white() -> None:
    _equal((255, 255, 255), UColor.hsl(0, 0, 100).toRgb())


def _hsl_black() -> None:
    _equal((0, 0, 0), UColor.hsl(0, 0, 0).toRgb())


def _hsl_gray() -> None:
    _rgb_close((128, 128, 128), UColor.hsl(0, 0, 50).toRgb(), 1)


def _hsl_360_equals_0() -> None:
    _equal(UColor.hsl(0, 100, 50).toRgb(), UColor.hsl(360, 100, 50).toRgb())


def _hsl_negative_wraps() -> None:
    _equal(UColor.hsl(330, 100, 50).toRgb(), UColor.hsl(-30, 100, 50).toRgb())


def _rgb_to_hsl_red() -> None:
    _close((0, 100, 50), UColor.rgb(255, 0, 0).toHsl(), 0.5)


def _rgb_to_hsl_black() -> None:
    _close((0, 0, 0), UColor.rgb(0, 0, 0).toHsl(), 0.1)


def _rgb_to_hsl_white() -> None:
    _close((0, 0, 100), UColor.rgb(255, 255, 255).toHsl(), 0.1)


# OklchTest cases.
def _oklch_black() -> None:
    _rgb_close((0, 0, 0), UColor.oklch(0, 0, 0).toRgb(), 1)


def _oklch_white() -> None:
    _rgb_close((255, 255, 255), UColor.oklch(1, 0, 0).toRgb(), 1)


def _oklch_gray_no_chroma() -> None:
    red, green, blue = UColor.oklch(0.5, 0, 0).toRgb()
    assert abs(red - green) <= 1 and abs(green - blue) <= 1


def _oklch_rgb_roundtrip(rgb: tuple[int, int, int]) -> None:
    _rgb_close(rgb, UColor.oklch(*UColor.rgb(*rgb).toOklch()).toRgb(), 2)


def _oklch_rgb_black() -> None:
    _close((0, 0), UColor.rgb(0, 0, 0).toOklch()[:2], 0.01)


def _oklch_rgb_white() -> None:
    _close((1, 0), UColor.rgb(255, 255, 255).toOklch()[:2], 0.01)


def _oklch_hue_cyclic() -> None:
    _equal(UColor.oklch(0.5, 0.15, 140).toRgb(), UColor.oklch(0.5, 0.15, 500).toRgb())


# StyleTest cases.
def _style_has_sgr(style: str, code: int, rgb: tuple[int, int, int]) -> None:
    result = getattr(UColor.rgb(*rgb), style)().fg()
    assert f"\x1b[{code}m" in result


def _style_bold() -> None:
    fg = UColor.rgb(255, 0, 0).bold().fg()
    assert "\x1b[1m" in fg and "\x1b[38;2;255;0;0m" in fg


def _style_italic() -> None:
    _style_has_sgr("italic", 3, (0, 255, 0))


def _style_underline() -> None:
    _style_has_sgr("underline", 4, (0, 0, 255))


def _style_strikethrough() -> None:
    _style_has_sgr("strikethrough", 9, (0, 0, 255))


def _style_dim() -> None:
    _style_has_sgr("dim", 2, (0, 0, 255))


def _style_blink() -> None:
    _style_has_sgr("blink", 5, (0, 0, 255))


def _style_reverse() -> None:
    _style_has_sgr("reverse", 7, (0, 0, 255))


def _style_chain() -> None:
    fg = UColor.rgb(255, 0, 0).bold().underline().fg()
    assert "\x1b[1m" in fg and "\x1b[4m" in fg and "\x1b[38;2;255;0;0m" in fg


def _style_wrap() -> None:
    result = UColor.css("red").bold().wrap("ERREUR")
    assert "\x1b[1m" in result and "\x1b[38;2;255;0;0m" in result
    assert result.endswith("\x1b[0m") and "ERREUR" in result


def _style_background() -> None:
    styled = UColor.css("white").on(UColor.css("darkred"))
    result = styled.wrap("X")
    assert "\x1b[38;2;255;255;255m" in result
    assert "\x1b[48;2;139;0;0m" in result and result.endswith("\x1b[0m")


def _style_bold_background() -> None:
    result = UColor.css("white").bold().on(UColor.css("darkred")).wrap("X")
    assert "\x1b[1m" in result
    assert "\x1b[38;2;255;255;255m" in result
    assert "\x1b[48;2;139;0;0m" in result


def _style_none_mode() -> None:
    UColor.forceMode(ColorMode.NONE)
    _equal("Hello", UColor.css("red").bold().underline().wrap("Hello"))


def _style_print_to_stream(styled: bool = False) -> None:
    stream = io.StringIO()
    color = UColor.rgb(255, 0, 0)
    if styled:
        color.bold().printTo(stream, "test")
    else:
        color.printTo(stream, "test")
    assert "test" in stream.getvalue()


# StyledColorContractTest cases.
def _styled_each_style_code_and_wrap() -> None:
    color = UColor.rgb(12, 34, 56)
    foreground = color.fg()
    cases = ((1, "bold"), (2, "dim"), (3, "italic"), (4, "underline"),
             (5, "blink"), (7, "reverse"), (9, "strikethrough"))
    for code, name in cases:
        styled = getattr(color, name)()
        prefix = f"\x1b[{code}m" + foreground
        _equal(prefix, styled.fg(), f"{name} prefix")
        _equal(prefix + "text\x1b[0m", styled.wrap("text"), f"{name} wrapping")


def _styled_chains_immutable_ordered_idempotent() -> None:
    color = UColor.rgb(1, 2, 3)
    bold = color.bold()
    chain = bold.bold().italic().underline().strikethrough().italic()
    _equal("\x1b[1m" + color.fg(), bold.fg())
    _equal("\x1b[1m\x1b[3m\x1b[4m\x1b[9m" + color.fg(), chain.fg())
    _equal(chain.fg() + "x\x1b[0m", chain.wrap("x"))
    _equal(f"StyledColor(fg={color}, bg=None, styles=[1, 3, 4, 9])", chain.toString())


def _styled_explicit_fg_bg_order() -> None:
    foreground, background = UColor.rgb(255, 0, 0), UColor.rgb(0, 0, 255)
    styled = foreground.bold().on(background).italic()
    prefix = "\x1b[1m\x1b[3m" + foreground.fg() + background.bg()
    _equal(prefix, styled.fg())
    _equal(background.bg(), styled.bg())
    _equal(prefix + "content\x1b[0m", styled.wrap("content"))
    _equal(prefix + "content\x1b[0m", styled.wrapBg("content"))
    _equal("", foreground.bold().bg())
    _raises(TypeError, lambda: foreground.on(None))
    _equal("", foreground.bold().on(None).bg())


def _styled_translucent_foreground_background() -> None:
    foreground, white = UColor.rgba(255, 0, 0, 128), UColor.rgb(255, 255, 255)
    _raises(RuntimeError, lambda: foreground.bold().fg())
    _raises(RuntimeError, lambda: foreground.italic().wrap("x"))
    rendered = foreground.bold().on(white).wrap("x")
    assert "\x1b[38;2;255;187;187m" in rendered
    assert white.bg() in rendered
    _equal("x", UColor.strip(rendered))
    _raises(RuntimeError, lambda: UColor.rgb(1, 2, 3).on(UColor.rgba(0, 0, 0, 128)).wrap("x"))
    UColor.forceMode(ColorMode.NONE)
    _equal("plain", foreground.bold().wrap("plain"))
    _equal("", foreground.bold().fg())


def _styled_print_helpers_stream() -> None:
    color = UColor.rgb(12, 34, 56)
    buffer = io.StringIO()
    color.printTo(buffer, "direct")
    color.bold().printTo(buffer, " styled")
    _equal(color.wrap("direct") + color.bold().wrap(" styled"), buffer.getvalue())

    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        color.print("P")
        color.println("L")
        color.printf("%s-%d", "F", 7)
        color.bold().println("S")
    expected = color.wrap("P") + color.wrap("L") + "\n" + color.wrap("F-7") + color.bold().wrap("S") + "\n"
    _equal(expected, output.getvalue())


def _styled_none_mode() -> None:
    UColor.forceMode(ColorMode.NONE)
    color = UColor.rgb(10, 20, 30)
    _equal("plain", color.bold().wrap("plain"))
    _equal("plain", color.bold().on(UColor.rgb(30, 20, 10)).wrapBg("plain"))
    _equal("", color.bold().fg())
    _equal("", color.bold().on(UColor.rgb(1, 2, 3)).bg())


# TerminalColorTest cases.
def _terminal_ansi16_bright_codes() -> None:
    UColor.forceMode(ColorMode.COLORS_16)
    _equal("\x1b[91m", UColor.rgb(255, 0, 0).fg())
    _equal("\x1b[101m", UColor.rgb(255, 0, 0).bg())
    _equal("\x1b[97m", UColor.rgb(255, 255, 255).fg())
    _equal("\x1b[107m", UColor.rgb(255, 255, 255).bg())
    _equal("\x1b[30m", UColor.rgb(0, 0, 0).fg())
    _equal("\x1b[40m", UColor.rgb(0, 0, 0).bg())


def _terminal_ansi256_gray_ramp() -> None:
    UColor.forceMode(ColorMode.COLORS_256)
    _equal(244, rgb_to_256(128, 128, 128))
    _equal("\x1b[38;5;244m", UColor.rgb(128, 128, 128).fg())
    _equal("\x1b[48;5;244m", UColor.rgb(128, 128, 128).bg())


def _terminal_no_color_precedence() -> None:
    _equal(ColorMode.NONE, detect_mode(True, {"NO_COLOR": "1", "FORCE_COLOR": "3"}))


def _terminal_force_color_levels() -> None:
    _equal(ColorMode.NONE, detect_mode(False, {"FORCE_COLOR": "0"}))
    _equal(ColorMode.COLORS_16, detect_mode(False, {"FORCE_COLOR": "1"}))
    _equal(ColorMode.COLORS_256, detect_mode(False, {"FORCE_COLOR": "2"}))
    _equal(ColorMode.TRUE_COLOR, detect_mode(False, {"FORCE_COLOR": "3"}))


def _terminal_auto_detection_capabilities() -> None:
    _equal(ColorMode.NONE, detect_mode(False, {"TERM": "xterm-256color"}))
    _equal(ColorMode.NONE, detect_mode(True, {"TERM": "dumb", "COLORTERM": "truecolor"}))
    _equal(ColorMode.TRUE_COLOR, detect_mode(True, {"TERM": "xterm-256color", "COLORTERM": "truecolor"}))
    _equal(ColorMode.COLORS_256, detect_mode(True, {"TERM": "xterm-256color"}))
    _equal(ColorMode.COLORS_16, detect_mode(True, {"TERM": "xterm"}))


def _terminal_empty_no_color_force_override() -> None:
    _equal(ColorMode.COLORS_16, detect_mode(True, {"NO_COLOR": ""}))
    UColor.forceMode(ColorMode.TRUE_COLOR)
    assert UColor.isSupported() and UColor.is24BitSupported()
    UColor.forceMode(ColorMode.NONE)
    assert not UColor.isSupported() and not UColor.is24BitSupported()


# TerminalPaletteContractTest cases.
def _palette_unique_ansi16() -> list[list[int]]:
    return [[index * 17, (15 - index) * 17, (index * 37) & 255] for index in range(16)]


def _palette_unique_256() -> list[list[int]]:
    return [[0, 1, index] for index in range(256)]


def _palette_mode_detection_contract() -> None:
    _equal(ColorMode.NONE, detect_mode(False, {}))
    _equal(ColorMode.NONE, detect_mode(False, {"TERM": "xterm-256color"}))
    _equal(ColorMode.COLORS_16, detect_mode(True, {}))
    _equal(ColorMode.NONE, detect_mode(True, {"TERM": "dumb"}))
    _equal(ColorMode.NONE, detect_mode(True, {"TERM": "dumb", "COLORTERM": "truecolor"}))
    _equal(ColorMode.TRUE_COLOR, detect_mode(True, {"TERM": "xterm", "COLORTERM": "TrUeCoLoR"}))
    _equal(ColorMode.TRUE_COLOR, detect_mode(True, {"COLORTERM": "24BIT"}))
    _equal(ColorMode.COLORS_256, detect_mode(True, {"TERM": "XTERM-256COLOR"}))
    _equal(ColorMode.COLORS_16, detect_mode(True, {"TERM": "vt100"}))
    _equal(ColorMode.NONE, detect_mode(True, {"NO_COLOR": "1", "FORCE_COLOR": "3"}))
    _equal(ColorMode.NONE, detect_mode(True, {"NO_COLOR": " ", "FORCE_COLOR": "3"}))
    _equal(ColorMode.COLORS_16, detect_mode(True, {"NO_COLOR": "", "FORCE_COLOR": "1"}))
    for value, expected in (("0", ColorMode.NONE), ("false", ColorMode.NONE),
                            ("OFF", ColorMode.NONE), ("never", ColorMode.NONE),
                            (" 1 ", ColorMode.COLORS_16), ("2", ColorMode.COLORS_256),
                            ("3", ColorMode.TRUE_COLOR), ("unexpected", ColorMode.TRUE_COLOR)):
        _equal(expected, detect_mode(False, {"FORCE_COLOR": value}))
    _equal(ColorMode.TRUE_COLOR, detect_mode(False, {"FORCE_COLOR": None}))
    _raises(TypeError, lambda: detect_mode(True, None))


def _palette_forced_modes_truecolor() -> None:
    color = UColor.rgb(12, 34, 56)
    UColor.forceMode(ColorMode.TRUE_COLOR)
    assert UColor.isSupported() and UColor.is24BitSupported()
    _equal("\x1b[38;2;12;34;56m", color.fg())
    _equal("\x1b[48;2;12;34;56m", color.bg())
    _equal("\x1b[38;2;12;34;56mX\x1b[0m", color.wrap("X"))
    _equal("\x1b[48;2;12;34;56mX\x1b[0m", color.wrapBg("X"))
    for mode in (ColorMode.COLORS_16, ColorMode.COLORS_256):
        UColor.forceMode(mode)
        assert UColor.isSupported() and not UColor.is24BitSupported()
    UColor.forceMode(ColorMode.NONE)
    assert not UColor.isSupported() and not UColor.is24BitSupported()
    _equal("", color.fg())
    _equal("", color.bg())
    _equal("X", color.wrap("X"))
    _equal("X", color.wrapBg("X"))
    _raises(TypeError, lambda: UColor.forceMode(None))


def _palette_translucency_modes() -> None:
    translucent = UColor.rgba(20, 30, 40, 254)
    for mode in (ColorMode.TRUE_COLOR, ColorMode.COLORS_256, ColorMode.COLORS_16):
        UColor.forceMode(mode)
        _raises(RuntimeError, translucent.fg)
        _raises(RuntimeError, translucent.bg)
        _raises(RuntimeError, lambda: translucent.wrap("text"))
        _raises(RuntimeError, lambda: translucent.wrapBg("text"))
    UColor.forceMode(ColorMode.NONE)
    _equal("", translucent.fg())
    _equal("", translucent.bg())
    _equal("text", translucent.wrap("text"))
    _equal("text", translucent.wrapBg("text"))


def _palette_all_ansi16_indices() -> None:
    colors = _palette_unique_ansi16()
    UColor.setTerminalPalette(TerminalPalette.ansi16(colors))
    UColor.forceMode(ColorMode.COLORS_16)
    for index, rgb in enumerate(colors):
        color = UColor.rgb(*rgb)
        foreground = 30 + index if index < 8 else 90 + index - 8
        background = 40 + index if index < 8 else 100 + index - 8
        _equal(f"\x1b[{foreground}m", color.fg(), f"ANSI 16 foreground index {index}")
        _equal(f"\x1b[{background}m", color.bg(), f"ANSI 16 background index {index}")


def _palette_all_256_indices() -> None:
    colors = _palette_unique_256()
    UColor.setTerminalPalette(TerminalPalette.colors256(colors))
    UColor.forceMode(ColorMode.COLORS_256)
    for index, rgb in enumerate(colors):
        color = UColor.rgb(*rgb)
        _equal(f"\x1b[38;5;{index}m", color.fg(), f"ANSI 256 foreground index {index}")
        _equal(f"\x1b[48;5;{index}m", color.bg(), f"ANSI 256 background index {index}")


def _palette_copy_and_invalid_tables() -> None:
    colors16, colors256 = _palette_unique_ansi16(), _palette_unique_256()
    first16, selected256 = colors16[4][:], colors256[42][:]
    palette = TerminalPalette.of(colors16, colors256)
    colors16[4][0] = 255
    colors16[4] = None  # type: ignore[assignment]
    colors256[42][2] = 0
    colors256[43] = None  # type: ignore[assignment]
    UColor.setTerminalPalette(palette)
    UColor.forceMode(ColorMode.COLORS_16)
    _equal("\x1b[34m", UColor.rgb(*first16).fg())
    UColor.forceMode(ColorMode.COLORS_256)
    _equal("\x1b[38;5;42m", UColor.rgb(*selected256).fg())
    assert UColor.getTerminalPalette() is not None
    _raises(TypeError, lambda: UColor.setTerminalPalette(None))
    _raises(TypeError, lambda: TerminalPalette.of(None, _palette_unique_256()))
    _raises(TypeError, lambda: TerminalPalette.of(_palette_unique_ansi16(), None))
    _raises(ValueError, lambda: TerminalPalette.ansi16([[0, 0, 0]] * 15))
    _raises(ValueError, lambda: TerminalPalette.colors256([[0, 0, 0]] * 255))
    rows = [[0, 0, 0] for _ in range(16)]
    rows[2] = None  # type: ignore[assignment]
    _raises(TypeError, lambda: TerminalPalette.ansi16(rows))
    rows = [[0, 0, 0] for _ in range(256)]
    rows[10] = None  # type: ignore[assignment]
    _raises(TypeError, lambda: TerminalPalette.colors256(rows))
    _raises(ValueError, lambda: TerminalPalette.ansi16([[0, 0]] + [[0, 0, 0]] * 15))
    _raises(ValueError, lambda: TerminalPalette.colors256([[0, 0, 0, 0]] + [[0, 0, 0]] * 255))
    _raises(ValueError, lambda: TerminalPalette.ansi16([[-1, 0, 0]] + [[0, 0, 0]] * 15))
    _raises(ValueError, lambda: TerminalPalette.colors256([[256, 0, 0]] + [[0, 0, 0]] * 255))


def _palette_duplicate_entries_first_index() -> None:
    UColor.setTerminalPalette(TerminalPalette.of([[0, 0, 0]] * 16, [[0, 0, 0]] * 256))
    UColor.forceMode(ColorMode.COLORS_16)
    _equal("\x1b[30m", UColor.rgb(0, 0, 0).fg())
    UColor.forceMode(ColorMode.COLORS_256)
    _equal("\x1b[38;5;0m", UColor.rgb(0, 0, 0).fg())


def _palette_standard_xterm_cube_gray_ramp() -> None:
    palette = standard_xterm256_palette_copy()
    _equal(256, len(palette))
    for index, expected in ((16, (0, 0, 0)), (21, (0, 0, 255)), (196, (255, 0, 0)),
                            (231, (255, 255, 255)), (232, (8, 8, 8)), (255, (238, 238, 238))):
        _equal(expected, palette[index])
    _equal(244, rgb_to_256(128, 128, 128))
    def mutate_tuple() -> None:
        palette[196] = (0, 0, 0)  # type: ignore[index]
    _raises(TypeError, mutate_tuple)
    _equal((255, 0, 0), standard_xterm256_palette_copy()[196])


# TerminalTextContractTest cases.
def _text_strip_control_families() -> None:
    _equal("plain", UColor.strip("\x1b[31mplain\x1b[0m"))
    _equal("plain", UColor.strip("\u009b31mplain\u009b0m"))
    _equal("text", UColor.strip("\x1b]0;title\x07text"))
    _equal("text", UColor.strip("\x1b]8;;https://example.test\x1b\\text\x1b]8;;\x1b\\"))
    _equal("text", UColor.strip("\u009d0;title\u009ctext"))
    _equal("text", UColor.strip("\x1bPdcs payload\x1b\\text"))
    _equal("text", UColor.strip("\x1bXsos payload\x1b\\text"))
    _equal("text", UColor.strip("\x1b^pm payload\x1b\\text"))
    _equal("text", UColor.strip("\x1b_apc payload\x1b\\text"))
    _equal("text", UColor.strip("\u0090dcs payload\u009ctext"))
    _equal("text", UColor.strip("\u009Esos payload\u009Ctext"))
    _equal("text", UColor.strip("\u009Fapc payload\u009Ctext"))
    _equal("saved", UColor.strip("\x1b7saved\x1b8"))
    _equal("designation", UColor.strip("\x1b(Bdesignation"))
    _equal(None, UColor.strip(None))


def _text_incomplete_control_sequences() -> None:
    _equal("visible", UColor.strip("visible\x1b"))
    _equal("visible", UColor.strip("visible\x1b[31"))
    _equal("visible", UColor.strip("visible\u009b31"))
    _equal("visible", UColor.strip("visible\x1b]unterminated OSC"))
    _equal("visible", UColor.strip("visible\x1bPlong DCS"))
    _equal("ABC\n\r\tDE", UColor.strip("A\x00B\x7fC\n\r\tD\u0085E"))
    _equal("", UColor.strip("\x00\x1b\u009c\x7f\u0080"))


def _text_visible_terminal_width() -> None:
    for text, width in (
        ("", 0), ("hello", 5), ("\tX", 9), ("abcd\t", 8), ("1234567\t", 8),
        ("alpha\nlonger", 6), ("0123456789\n中", 10), ("e\u0301", 1), ("a\u20dd", 1),
        ("中", 2), ("漢字", 4), ("A\ufe0f", 2), ("❤️", 2), ("👍🏽", 2), ("👩‍💻", 2),
        ("👨‍👩‍👧‍👦", 2), ("🇫🇷", 2), ("🇦🇧🇨", 4), ("\x1b[31mred\x1b[0m", 3),
    ):
        _equal(width, UColor.visibleLength(text), repr(text))
    _raises(TypeError, lambda: UColor.visibleLength(None))


def _text_escape_controls() -> None:
    _equal("A␀B␍C␛[31mD␡E�F�G", UColor.escapeAnsi("A\x00B\rC\x1b[31mD\x7fE\u0080F\u009fG"))
    _equal("line\n\tindent", UColor.escapeAnsi("line\n\tindent"))
    _raises(TypeError, lambda: UColor.escapeAnsi(None))


def _text_osc8_links() -> None:
    url = "https://example.test/path?q=a%20b"
    linked = UColor.link("open\x1b[31m docs", url)
    _equal(f"\x1b]8;;{url}\x1b\\open␛[31m docs\x1b]8;;\x1b\\", linked)
    _equal("open␛[31m docs", UColor.strip(linked))
    without_osc = linked.replace(f"\x1b]8;;{url}\x1b\\", "").replace("\x1b]8;;\x1b\\", "")
    _equal("open␛[31m docs", without_osc)
    UColor.forceMode(ColorMode.NONE)
    _equal("open␛[31m docs", UColor.link("open\x1b[31m docs", url))
    for bad_url in ("https://x\n.example", "https://x\x7f.example", "https://x\u0085.example"):
        _raises(ValueError, lambda bad_url=bad_url: UColor.link("text", bad_url))
    _raises(TypeError, lambda: UColor.link(None, url))
    _raises(TypeError, lambda: UColor.link("text", None))


# UColorApiContractTest cases.
def _api_integer_factories_hex_lengths() -> None:
    _equal((0, 255, 17), UColor.rgb(-1, 300, 17).toRgb())
    _equal((255, 0, 17, 255), UColor.rgba(300, -1, 17, 999).toRgba())
    _equal((255, 0, 17, 0), UColor.rgba(300, -1, 17, -4).toRgba())
    _equal((170, 187, 204), UColor.hex("abc").toRgb())
    _equal((170, 187, 204, 221), UColor.hex("#AbCd").toRgba())
    _equal((17, 34, 51, 255), UColor.hex("112233").toRgba())
    _equal((17, 34, 51, 128), UColor.hex("#11223380").toRgba())
    _equal("#112233", UColor.hex("112233").toHex())
    _equal("#11223380", UColor.hex("#11223380").toHexWithAlpha())
    _raises(TypeError, lambda: UColor.hex(None))
    for invalid in ("", "#", "12", "12345", "1234567", "123456789", "##123456", "#12xz56"):
        _raises(ValueError, lambda invalid=invalid: UColor.hex(invalid))


def _api_double_alpha_factories() -> None:
    alpha = 0.3141592653589793
    values = (
        UColor.hsla(20, 50, 50, alpha), UColor.srgb(0.2, 0.3, 0.4, alpha),
        UColor.linearSrgb(0.2, 0.3, 0.4, alpha), UColor.hwba(20, 10, 10, alpha),
        UColor.oklcha(0.6, 0.1, 20, alpha), UColor.oklaba(0.6, 0.1, -0.1, alpha),
        UColor.laba(60, 10, -10, alpha), UColor.lcha(60, 10, 20, alpha),
        UColor.cmyka(20, 30, 40, 10, alpha), UColor.displayP3(0.2, 0.3, 0.4, alpha),
        UColor.linearDisplayP3(0.2, 0.3, 0.4, alpha), UColor.a98Rgb(0.2, 0.3, 0.4, alpha),
        UColor.rec2020(0.2, 0.3, 0.4, alpha), UColor.proPhotoRgb(0.2, 0.3, 0.4, alpha),
        UColor.xyzD65(0.2, 0.3, 0.4, alpha), UColor.xyzD50(0.2, 0.3, 0.4, alpha),
        UColor.fromColorSpace(SRGBColorSpace(), (0.2, 0.3, 0.4), alpha=alpha),
    )
    assert all(value.alpha() == alpha for value in values)
    _equal(round(alpha * 255), values[1].toRgba()[3])
    _equal(0.0, UColor.srgb(0, 0, 0, -1).alpha())
    _equal(1.0, UColor.srgb(0, 0, 0, 2).alpha())


def _api_conversion_tuple_contracts() -> None:
    color = UColor.srgb(0.2, 0.4, 0.6, 0.8)
    lengths = (color.toRgb(), color.toSrgb(), color.toLinearSrgb(), color.toXyzD65(), color.toXyzD50(),
               color.toHsl(), color.toDisplayP3(), color.toLinearDisplayP3(), color.toA98Rgb(),
               color.toRec2020(), color.toProPhotoRgb(), color.toOklab(), color.toOklch(),
               color.toLab(), color.toLch())
    assert all(len(values) == 3 for values in lengths)
    _equal(4, len(color.toRgba()))
    _equal(4, len(color.toCmyk()))
    for values in (color.toRgb(), color.toRgba(), color.toSrgb(), color.toXyzD65()):
        def mutate(values=values) -> None:
            values[0] = -1  # type: ignore[index]
        _raises(TypeError, mutate)
    _equal(51, color.toRgb()[0])
    _equal(204, color.toRgba()[3])
    assert color.toSrgb()[0] == pytest.approx(0.2, abs=2e-7)
    assert color.toXyzD65()[0] > 0


def _api_equality_hash_string() -> None:
    first = UColor.rgb(1, 2, 3)
    same = UColor.srgb(1 / 255.0, 2 / 255.0, 3 / 255.0)
    _equal(first, same)
    _equal(hash(first), hash(same))
    _equal("UColor(r=1, g=2, b=3)", first.toString())
    _equal(first, first)
    assert first != UColor.rgba(1, 2, 3, 254)
    assert first != UColor.rgb(1, 2, 4)
    assert not (first == None)  # noqa: E711 - parity with Java's assertNotEquals(first, null).
    assert first != "not a color"
    p3_green = UColor.displayP3(0, 1, 0)
    assert p3_green != UColor.rgb(0, 255, 0)
    assert p3_green.toString().startswith("UColor(xyzD65=(")


def _api_composite_linear_light() -> None:
    red, blue = UColor.rgb(255, 0, 0), UColor.rgb(0, 0, 255)
    _equal(red, red.compositeOn(blue))
    _equal(blue, UColor.rgba(255, 0, 0, 0).compositeOn(blue))
    _equal((0, 0, 0, 0), UColor.rgba(255, 0, 0, 0).compositeOn(UColor.rgba(0, 255, 0, 0)).toRgba())
    _equal((255, 187, 187, 255), UColor.rgba(255, 0, 0, 128).compositeOn(UColor.rgb(255, 255, 255)).toRgba())
    _equal((0, 0, 188, 255), UColor.rgba(0, 0, 255, 128).compositeOn(UColor.rgb(0, 0, 0)).toRgba())
    _raises(TypeError, lambda: red.compositeOn(None))


def _api_mix_oklab_alpha() -> None:
    red, blue = UColor.rgb(255, 0, 0), UColor.rgb(0, 0, 255)
    _equal(red, red.mix(blue, 0))
    _equal(blue, red.mix(blue, 1))
    assert red != red.mix(blue, 0.5)
    red_ok, blue_ok = red.toOklab(), blue.toOklab()
    expected = tuple((first + second) / 2 for first, second in zip(red_ok, blue_ok))
    _close(expected, red.mix(blue, 0.5).toOklab(), 2e-6)
    transparent_red = UColor.rgba(255, 0, 0, 0)
    _equal((0, 0, 255, 128), transparent_red.mix(UColor.rgba(0, 0, 255, 255), 0.5).toRgba())
    _equal((0, 0, 0, 0), UColor.rgba(255, 0, 0, 0).mix(UColor.rgba(0, 255, 0, 0), 0.5).toRgba())
    _raises(TypeError, lambda: red.mix(None, 0.5))
    for invalid in (-0.0001, 1.0001, float("nan"), float("inf")):
        _raises(ValueError, lambda invalid=invalid: red.mix(blue, invalid))


def _api_lightness_chroma_alpha() -> None:
    source = UColor.srgb(0.4, 0.3, 0.2, 0.37)
    original = source.toOklch()
    lighter, darker, saturated = source.lighten(0.1), source.darken(0.1), source.saturate(0.05)
    assert lighter.toOklch()[0] > original[0]
    assert darker.toOklch()[0] < original[0]
    assert saturated.toOklch()[1] > original[1]
    for transformed in (lighter, darker, saturated):
        _equal(source.alpha(), transformed.alpha())
    assert source.lighten(1).toOklch()[0] == pytest.approx(1.0, abs=2e-6)
    assert source.darken(1).toOklch()[0] == pytest.approx(0.0, abs=2e-6)
    assert source.saturate(-10).toOklch()[1] == pytest.approx(0.0, abs=2e-6)
    _close((original[0],), (source.lighten(0).toOklch()[0],), 2e-6)
    _close((original[0],), (source.darken(0).toOklch()[0],), 2e-6)
    for invalid in (-0.01, 1.01):
        _raises(ValueError, lambda invalid=invalid: source.lighten(invalid))
        _raises(ValueError, lambda invalid=invalid: source.darken(invalid))


def _api_wcag_contrast() -> None:
    black, white, gray = UColor.rgb(0, 0, 0), UColor.rgb(255, 255, 255), UColor.rgb(128, 128, 128)
    _equal(0.0, black.relativeLuminance())
    assert white.relativeLuminance() == pytest.approx(1.0, abs=1e-9)
    _equal(21.0, black.contrastRatio(white))
    _equal(21.0, white.contrastRatio(black))
    assert gray.contrastRatio(white) == pytest.approx(3.9494396480, abs=1e-8)
    _equal(black, white.bestTextColor())
    _equal(white, black.bestTextColor())
    _equal(black, UColor.rgb(200, 200, 200).bestTextColor())
    _equal(white, UColor.rgb(40, 50, 60).bestTextColor())
    _raises(TypeError, lambda: white.contrastRatio(None))
    translucent = UColor.rgba(1, 2, 3, 128)
    _raises(RuntimeError, translucent.relativeLuminance)
    _raises(RuntimeError, lambda: translucent.contrastRatio(white))
    _raises(RuntimeError, translucent.bestTextColor)


def _api_gradient_rainbow_contracts() -> None:
    first, last = UColor.rgb(12, 34, 56), UColor.rgb(210, 180, 90)
    singleton = UColor.gradient(first, last, 1)
    _equal(1, len(singleton))
    _equal(first, singleton[0])
    _raises((AttributeError, TypeError), lambda: singleton.append(last))
    gradient = UColor.gradient(first, last, 9)
    _equal(9, len(gradient))
    _equal(first, gradient[0])
    _equal(last, gradient[8])
    def mutate_gradient() -> None:
        gradient[1] = first  # type: ignore[index]
    _raises(TypeError, mutate_gradient)
    for steps in (0, -1):
        _raises(ValueError, lambda steps=steps: UColor.gradient(first, last, steps))
    _raises(TypeError, lambda: UColor.gradient(None, last, 2))
    _raises(TypeError, lambda: UColor.gradient(first, None, 2))
    rainbow = UColor.rainbow(24)
    _equal(24, len(rainbow))
    _equal(24, len(set(rainbow)))
    assert rainbow[0] != rainbow[23]
    _raises((AttributeError, TypeError), lambda: rainbow.append(first))
    _equal(1, len(UColor.rainbow(1)))
    for steps in (0, -1):
        _raises(ValueError, lambda steps=steps: UColor.rainbow(steps))


# UColorTest cases.
JAVA_TEST_CASES.extend([
    ("ExpandedColorSupportTest.displayP3ValuesSurviveAnSrgbPreview", _expanded_p3_preview),
    ("ExpandedColorSupportTest.cssColorFunctionsSupportModernSeparatorsAndAlpha", _expanded_css_modern_separators),
    ("ExpandedColorSupportTest.extendedRgbChannelsAndAlphaRemainUnquantized", _expanded_extended_rgb_alpha),
    ("ExpandedColorSupportTest.rgbProfilesAndXyzRoundTripWithoutGamutClipping", _expanded_rgb_profiles_xyz),
    ("ExpandedColorSupportTest.profileConversionsAreAvailableThroughTheJdkColorSpaceApi", _expanded_profile_api),
    ("ExpandedColorSupportTest.cssColorProfilesAndCieLabRoundTrip", _expanded_css_profiles_lab),
    ("ExpandedColorSupportTest.cmykIccOverloadsRejectNonCmykProfilesClearly", _expanded_cmyk_rejects_srgb_icc),
    ("ExpandedColorSupportTest.customTerminalPalettesAreSupportedAndCopied", _expanded_custom_terminal_palettes),
    ("ExpandedColorSupportTest.stripsControlSequencesAndCalculatesTerminalCellWidths", _expanded_strip_cell_width),
    ("ExpandedColorSupportTest.escapesControlInjectionAndGeneratesSafeOsc8Links", _expanded_safe_links),
    ("HslTest.hslRed", _hsl_red),
    ("HslTest.hslGreen", _hsl_green),
    ("HslTest.hslBlue", _hsl_blue),
    ("HslTest.hslWhite", _hsl_white),
    ("HslTest.hslBlack", _hsl_black),
    ("HslTest.hslGray", _hsl_gray),
    ("HslTest.hsl360SameAs0", _hsl_360_equals_0),
    ("HslTest.hslNegativeWraps", _hsl_negative_wraps),
    ("HslTest.rgbToHslRed", _rgb_to_hsl_red),
    ("HslTest.rgbToHslBlack", _rgb_to_hsl_black),
    ("HslTest.rgbToHslWhite", _rgb_to_hsl_white),
    ("OklchTest.oklchBlack", _oklch_black),
    ("OklchTest.oklchWhite", _oklch_white),
    ("OklchTest.oklchGrayNoChroma", _oklch_gray_no_chroma),
    ("OklchTest.oklchRoundTrip", lambda: _oklch_rgb_roundtrip((255, 100, 50))),
    ("OklchTest.oklchRoundTripGreen", lambda: _oklch_rgb_roundtrip((0, 200, 100))),
    ("OklchTest.oklchRoundTripBlue", lambda: _oklch_rgb_roundtrip((50, 50, 200))),
    ("OklchTest.rgbToOklchBlack", _oklch_rgb_black),
    ("OklchTest.rgbToOklchWhite", _oklch_rgb_white),
    ("OklchTest.oklchHueCyclic", _oklch_hue_cyclic),
    ("StyleTest.boldContainsBoldCode", _style_bold),
    ("StyleTest.italicContainsItalicCode", _style_italic),
    ("StyleTest.underlineContainsCode", _style_underline),
    ("StyleTest.strikethroughContainsCode", _style_strikethrough),
    ("StyleTest.dimContainsCode", _style_dim),
    ("StyleTest.blinkContainsCode", _style_blink),
    ("StyleTest.reverseContainsCode", _style_reverse),
    ("StyleTest.chainingStyles", _style_chain),
    ("StyleTest.wrapWithStyle", _style_wrap),
    ("StyleTest.onBackground", _style_background),
    ("StyleTest.boldOnBackground", _style_bold_background),
    ("StyleTest.modeNoneStyled", _style_none_mode),
    ("StyleTest.printToStream", lambda: _style_print_to_stream(False)),
    ("StyleTest.styledPrintToStream", lambda: _style_print_to_stream(True)),
    ("StyledColorContractTest.eachTextStyleUsesItsStandardSgrCodeAndCanBeWrapped", _styled_each_style_code_and_wrap),
    ("StyledColorContractTest.styleChainsAreImmutableOrderedAndIdempotent", _styled_chains_immutable_ordered_idempotent),
    ("StyledColorContractTest.explicitForegroundAndBackgroundComposeWithStylesInSequence", _styled_explicit_fg_bg_order),
    ("StyledColorContractTest.translucentForegroundIsCompositedOnlyAgainstAnExplicitOpaqueBackground", _styled_translucent_foreground_background),
    ("StyledColorContractTest.printHelpersWriteTheSameWrappedTextAndAlwaysRestoreTheOutputStream", _styled_print_helpers_stream),
    ("StyledColorContractTest.noneModeKeepsStyledAndBackgroundTextPlain", _styled_none_mode),
    ("TerminalColorTest.ansi16UsesValidBrightForegroundAndBackgroundCodes", _terminal_ansi16_bright_codes),
    ("TerminalColorTest.ansi256MappingConsidersGrayscaleRamp", _terminal_ansi256_gray_ramp),
    ("TerminalColorTest.noColorTakesPrecedenceOverForceColor", _terminal_no_color_precedence),
    ("TerminalColorTest.forceColorWorksWithoutTtyAndMapsLevels", _terminal_force_color_levels),
    ("TerminalColorTest.autoDetectionUsesDeclaredCapabilitiesWithoutGuessingTruecolor", _terminal_auto_detection_capabilities),
    ("TerminalColorTest.emptyNoColorDoesNotDisableAndForceModeOverridesDetection", _terminal_empty_no_color_force_override),
])

JAVA_TEST_CASES.extend([
    ("TerminalPaletteContractTest.modeDetectionHonorsNoColorForceLevelsAndTerminalCapabilities", _palette_mode_detection_contract),
    ("TerminalPaletteContractTest.forcedModesReportCapabilitiesAndRenderTruecolorSequencesExactly", _palette_forced_modes_truecolor),
    ("TerminalPaletteContractTest.translucentColorsRequireCompositingInEveryColorEmittingModeOnly", _palette_translucency_modes),
    ("TerminalPaletteContractTest.allSixteenCustomAnsiEntriesMapToTheCorrectForegroundAndBackgroundCodes", _palette_all_ansi16_indices),
    ("TerminalPaletteContractTest.all256CustomEntriesMapToTheirExactForegroundAndBackgroundIndexes", _palette_all_256_indices),
    ("TerminalPaletteContractTest.palettesCopyCallerArraysAndRejectInvalidTables", _palette_copy_and_invalid_tables),
    ("TerminalPaletteContractTest.duplicatePaletteEntriesResolveDeterministicallyToTheFirstIndex", _palette_duplicate_entries_first_index),
    ("TerminalPaletteContractTest.standardXtermPaletteHasTheExpectedCubeAndGrayscaleRamp", _palette_standard_xterm_cube_gray_ramp),
    ("TerminalTextContractTest.stripRemovesSevenBitAndEightBitEcma48SequenceFamilies", _text_strip_control_families),
    ("TerminalTextContractTest.incompleteSequencesAndStandaloneControlsAreRemovedWithoutLeakingIntroducers", _text_incomplete_control_sequences),
    ("TerminalTextContractTest.visibleLengthMeasuresCellsForTabsLinesAndCommonUnicodeClusters", _text_visible_terminal_width),
    ("TerminalTextContractTest.escapeAnsiTurnsUnsafeControlsIntoVisibleCharactersAndPreservesTabAndNewline", _text_escape_controls),
    ("TerminalTextContractTest.osc8LinksUseSafeTextValidateUrlsAndRespectNoColorMode", _text_osc8_links),
    ("UColorApiContractTest.integerFactoriesClampAndHexAcceptsOnlyTheDocumentedLengths", _api_integer_factories_hex_lengths),
    ("UColorApiContractTest.allDoubleAlphaFactoryFamiliesPreserveAlphaWithoutByteQuantization", _api_double_alpha_factories),
    ("UColorApiContractTest.conversionArraysAreFreshAndExposeTheDocumentedComponentOrder", _api_conversion_tuple_contracts),
    ("UColorApiContractTest.equalityHashingAndStringRepresentationUseTheStoredColorAndAlpha", _api_equality_hash_string),
    ("UColorApiContractTest.compositingImplementsAlphaCompositingInLinearLight", _api_composite_linear_light),
    ("UColorApiContractTest.mixIsOklabInterpolatedAlphaPremultipliedAndValidatesItsAmount", _api_mix_oklab_alpha),
    ("UColorApiContractTest.lightnessAndChromaChangesRespectBoundsAndPreserveAlpha", _api_lightness_chroma_alpha),
    ("UColorApiContractTest.wcagContrastRequiresOpaqueColorsAndSelectsTheHigherContrastText", _api_wcag_contrast),
    ("UColorApiContractTest.gradientsAndRainbowPalettesHaveValidatedImmutableEndpoints", _api_gradient_rainbow_contracts),
    ("UColorTest.rgbBasic", lambda: _equal((255, 100, 50), UColor.rgb(255, 100, 50).toRgb())),
    ("UColorTest.rgbClamping", lambda: _equal((255, 0, 50), UColor.rgb(300, -10, 50).toRgb())),
    ("UColorTest.hexFull", lambda: _equal((255, 100, 50), UColor.hex("#FF6432").toRgb())),
    ("UColorTest.hexNoHash", lambda: _equal((255, 100, 50), UColor.hex("FF6432").toRgb())),
    ("UColorTest.hexShorthand", lambda: _equal((255, 0, 0), UColor.hex("#F00").toRgb())),
    ("UColorTest.hexShorthandNoHash", lambda: _equal((255, 0, 0), UColor.hex("F00").toRgb())),
    ("UColorTest.hexCaseInsensitive", lambda: _equal((255, 100, 50), UColor.hex("ff6432").toRgb())),
    ("UColorTest.hexInvalidChars", lambda: _raises(ValueError, lambda: UColor.hex("GGG"))),
    ("UColorTest.hexInvalidLength", lambda: _raises(ValueError, lambda: UColor.hex("#12345"))),
    ("UColorTest.hexBlackShort", lambda: _equal((0, 0, 0), UColor.hex("#000").toRgb())),
    ("UColorTest.hexWhiteShort", lambda: _equal((255, 255, 255), UColor.hex("fff").toRgb())),
    ("UColorTest.fgSequence", lambda: _equal("\x1b[38;2;255;0;0m", UColor.rgb(255, 0, 0).fg())),
    ("UColorTest.bgSequence", lambda: _equal("\x1b[48;2;255;0;0m", UColor.rgb(255, 0, 0).bg())),
    ("UColorTest.wrapSequence", lambda: _equal("\x1b[38;2;255;0;0mX\x1b[0m", UColor.rgb(255, 0, 0).wrap("X"))),
    ("UColorTest.wrapBgSequence", lambda: _equal("\x1b[48;2;255;0;0mX\x1b[0m", UColor.rgb(255, 0, 0).wrapBg("X"))),
    ("UColorTest.reset", lambda: _equal("\x1b[0m", UColor.reset())),
    ("UColorTest.stripAnsi", lambda: _equal("Hello", UColor.strip("\x1b[31mHello\x1b[0m"))),
    ("UColorTest.stripNull", lambda: _equal(None, UColor.strip(None))),
    ("UColorTest.stripNoAnsi", lambda: _equal("Hello", UColor.strip("Hello"))),
    ("UColorTest.modeNoneProducesPlainText", lambda: _mode_none_plain_text()),
    ("UColorTest.toStringFormat", lambda: _equal("UColor(r=255, g=100, b=50)", UColor.rgb(255, 100, 50).toString())),
    ("UColorTest.equalsAndHashCode", lambda: _equal_color_hash()),
    ("UColorTest.toHex", lambda: _equal("#FF6432", UColor.rgb(255, 100, 50).toHex())),
])


def _mode_none_plain_text() -> None:
    UColor.forceMode(ColorMode.NONE)
    color = UColor.rgb(255, 0, 0)
    _equal("", color.fg())
    _equal("", color.bg())
    _equal("Hello", color.wrap("Hello"))


def _equal_color_hash() -> None:
    first, second = UColor.rgb(255, 100, 50), UColor.hex("#FF6432")
    _equal(first, second)
    _equal(hash(first), hash(second))


assert len(JAVA_TEST_CASES) == 148, f"Expected one pytest case per Java @Test, got {len(JAVA_TEST_CASES)}"


def test_java_junit_inventory_matches_the_python_parity_map() -> None:
    java_test_dir = Path(__file__).resolve().parents[2] / "src" / "test" / "java" / "ucolor"
    if not java_test_dir.is_dir():
        pytest.skip("Java test sources are not present in this Python-only distribution")
    java_cases = {
        f"{source.stem}.{method}"
        for source in java_test_dir.glob("*.java")
        for method in re.findall(r"@Test\s+void\s+(\w+)\s*\(", source.read_text(encoding="utf-8"))
    }
    python_cases = {name for name, _ in JAVA_TEST_CASES}
    assert java_cases == python_cases, (
        f"Java cases missing from Python parity map: {sorted(java_cases - python_cases)}; "
        f"Python cases absent from Java: {sorted(python_cases - java_cases)}"
    )


@pytest.mark.parametrize(
    ("java_test_case", "run_case"),
    JAVA_TEST_CASES,
    ids=[name for name, _ in JAVA_TEST_CASES],
)
def test_java_junit_contract_case(java_test_case: str, run_case: Callable[[], object]) -> None:
    run_case()
